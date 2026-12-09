#!/usr/bin/python3
# -*- coding: utf-8 -*-
# (c) B.Kerler 2018-2026 GPLv3 License
import logging
import time
from enum import Enum

from mtkclient.Library.gui_utils import LogBase, logsetup


class META(metaclass=LogBase):
    class Mode(Enum):
        FASTBOOT = b"FASTBOOT"  # fastboot mode
        META = b"METAMETA"  # MAUI META mode
        EMETA = b"ADVEMETA"  # Advanced META mode
        FACT = b"FACTFACT"  # Factory menu
        ATE = b"FACTORYM"  # ATE Signaling Test
        READY = b"READY"
        ATNBOOT = b"AT+NBOOT"

    _ACK_RESPONSES = (
        b"TOOBTSAF",
        b"ATEMEVDX",
        b"ATEMATEM",
        b"TCAFTCAF",
        b"MYROTCAF",
    )

    def __init__(self, mtk, loglevel=logging.INFO):
        self.mtk = mtk
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(
            self, self.__logger, loglevel, mtk.config.gui
        )
        self.config = mtk.config

    def _close_port(self):
        try:
            if self.mtk and getattr(self.mtk, "port", None):
                self.mtk.port.close(reset=False)
        except Exception:
            pass

    def _read_chunk(self, cdc, maxinsize: int, timeout_ms: int = 200) -> bytes:
        if getattr(cdc, "is_serial", False):
            dev = getattr(cdc, "device", None)
            waiting = int(getattr(dev, "in_waiting", 0) or 0) if dev is not None else 0
            read_len = min(maxinsize, waiting) if waiting > 0 else 8
            data = cdc.read(read_len, timeout=timeout_ms)
        else:
            data = cdc.EP_IN.read(maxinsize, timeout=timeout_ms)
        return bytes(data) if data else b""

    def _write_chunk(self, cdc, payload: bytes, timeout_ms: int = 400) -> bool:
        if getattr(cdc, "is_serial", False):
            return bool(cdc.write(payload))
        written = cdc.EP_OUT.write(payload, timeout=timeout_ms)
        return written is None or written == len(payload)

    def init(
        self,
        metamode: bytes,
        maxtries=None,
        display=True,
        timeout_s: float = 8.0,
        cancel_check=None,
    ) -> bool:
        if display:
            self.info(
                f"Waiting for PreLoader port to complete {metamode.decode('ascii', errors='ignore')} handshake..."
            )
        port = self.mtk.port
        deadline = time.monotonic() + max(0.5, float(timeout_s))
        counter = 0

        try:
            while time.monotonic() < deadline:
                if cancel_check and cancel_check():
                    return False
                if maxtries is not None and counter >= maxtries:
                    break

                try:
                    connected = port.wait_for_device(max_attempts=1, wait=False, quiet=True)
                except Exception as err:
                    self.debug(f"META port probe error: {err}")
                    connected = False

                cdc = port.cdc
                pid = getattr(cdc, "pid", None)
                if connected and getattr(cdc, "connected", False) and pid in (0x2000, None):
                    counter += 1
                    try:
                        cdc.set_line_coding(921600, 0, 8, 1)
                        cdc.setcontrollinestate(rts=True, dtr=True)
                    except Exception:
                        pass

                    if getattr(cdc, "is_serial", False):
                        maxinsize = 64
                    else:
                        maxinsize = max(64, int(getattr(getattr(cdc, "EP_IN", None), "wMaxPacketSize", 64) or 64))

                    rx_buf = bytearray()
                    sent_mode = False
                    while time.monotonic() < deadline:
                        if cancel_check and cancel_check():
                            return False
                        try:
                            chunk = self._read_chunk(cdc, maxinsize, timeout_ms=200)
                        except Exception as err:
                            self.debug(f"META read error: {err}")
                            break
                        if not chunk:
                            continue
                        rx_buf.extend(chunk)

                        if not sent_mode and b"READY" in rx_buf:
                            self.debug("PreLoader READY received, sending META boot command...")
                            if not self._write_chunk(cdc, metamode):
                                break
                            sent_mode = True
                            idx = rx_buf.rfind(b"READY")
                            rx_buf = rx_buf[idx + len(b"READY"):]
                            continue

                        if sent_mode:
                            data = bytes(rx_buf)
                            if any(ack in data for ack in self._ACK_RESPONSES):
                                if b"ATEMATEM" in data:
                                    try:
                                        self._write_chunk(cdc, b"\x04\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\xC0")
                                        self._write_chunk(cdc, b"\x04\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\xC0")
                                        self._write_chunk(cdc, b"\x06\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\xC0\x00\x80\x00\x00")
                                        self._read_chunk(cdc, 13, timeout_ms=200)
                                    except Exception:
                                        pass
                                try:
                                    self._write_chunk(cdc, b"DISCONNECT")
                                except Exception:
                                    pass
                                return True
                            if b"METAFORB" in data:
                                self.warning(
                                    f"PreLoader rejected {metamode.decode('ascii', errors='ignore')} (METAFORB)."
                                )
                                return False

                    self._close_port()
                else:
                    if getattr(cdc, "connected", False):
                        self._close_port()

                if time.monotonic() < deadline and not (cancel_check and cancel_check()):
                    time.sleep(0.05)
        finally:
            self._close_port()

        return False
