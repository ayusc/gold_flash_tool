import os
import sys
import time
import logging
from struct import unpack
from typing import List, Optional, Callable, Dict, Any

from core.device_info import PartitionInfo, DeviceInfo, StorageInfo
from core.gold_resolver import resolve_gold_da, resolve_gold_preloader, resolve_gold_kaeru, resolve_gold_lk

SUPPORTED_HW_CODE = 0x989
SUPPORTED_HW_SUB_CODE = 0x8A00

class MtkLogHandler(logging.Handler):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self._last_msg = ""
        self._last_time = 0.0

    def emit(self, record):
        try:
            msg = record.getMessage().strip()
            if not msg:
                return

            now = time.time()
            if msg == self._last_msg and (now - self._last_time) < 0.2:
                return
            self._last_msg = msg
            self._last_time = now

            lvl = record.levelname.lower()
            if lvl in ["critical", "error"]:
                self.engine.log("error", f"[DA] {msg}")
            elif lvl == "warning":
                self.engine.log("warning", f"[DA] {msg}")
            elif lvl == "info" and "waiting for preloader" not in msg.lower() and any(
                k in msg.lower() for k in [
                    "status", "error", "write", "flash", "protect", "seccfg",
                    "denied", "lock", "fail", "success", "jumping", "received",
                    "stage", "vcom", "usbdk", "winusb", "libusb0", "usb link", "serial port", "appleusbcdc", "handshake", "device detected",
                ]
            ):
                self.engine.log("info", f"[DA] {msg}")

            if not self.engine.is_connected and self.engine.progress_callback:
                msg_low = msg.lower()
                if "uploading xflash stage 1" in msg_low or "uploading stage 1" in msg_low:
                    self.engine.progress_callback(55, 100, "Uploading Stage 1 Download-Agent (0x200000)...")
                elif "successfully uploaded stage 1" in msg_low:
                    self.engine.progress_callback(65, 100, "Stage 1 uploaded, syncing...")
                elif "da sync" in msg_low:
                    self.engine.progress_callback(68, 100, "DA Sync acknowledged by hardware...")
                elif "uploading stage 2" in msg_low:
                    self.engine.progress_callback(72, 100, "Uploading Stage 2 Download-Agent (0x40000000)...")
                elif "successfully uploaded stage 2" in msg_low:
                    self.engine.progress_callback(80, 100, "Stage 2 uploaded • SLA policy accepted")
        except Exception:
            pass

class GoldEngine:

    def __init__(self):
        self.device_info = DeviceInfo()
        self.is_connected = False
        self._cancel_requested = False

        self.mtk = None
        self.da_handler = None
        self.log_callback: Optional[Callable[[str, str], None]] = None
        self.progress_callback: Optional[Callable[[int, int, str], None]] = None
        self._active_task_total_bytes = 0
        self._current_partition_name = ""
        self._current_partition_index = 0
        self._total_partitions = 0

    def log(self, level: str, message: str):
        if self.log_callback:
            self.log_callback(level, message)
        else:
            print(f"[{level.upper()}] {message}")

    def cancel(self):
        self._cancel_requested = True
        self.log("warning", "Operation cancellation requested...")
        try:
            if self.mtk and hasattr(self.mtk, "port") and self.mtk.port:
                if hasattr(self.mtk.port, "cdc") and self.mtk.port.cdc:
                    self.mtk.port.cdc.connected = False
                    try:
                        self.mtk.port.cdc.close()
                    except Exception:
                        pass
                if hasattr(self.mtk.port, "serial") and self.mtk.port.serial:
                    try:
                        self.mtk.port.serial.reset_input_buffer()
                        self.mtk.port.serial.reset_output_buffer()
                        self.mtk.port.serial.close()
                    except Exception:
                        pass
        except Exception:
            pass

    def connect(self) -> bool:
        self._cancel_requested = False

        gold_da = resolve_gold_da()
        gold_pl = resolve_gold_preloader()

        self.log("info", "Starting device connection...")
        self.log("info", "Target: Xiaomi Redmi Note 13 5G / 13R Pro / Poco X6 Neo (gold / iron • Dimensity 6080)")
        self.log("info", f"DA file: {os.path.basename(gold_da)}")
        self.log("info", f"Preloader file: {os.path.basename(gold_pl)}")
        self.log("info", "Waiting for MediaTek PreLoader USB VCOM port...")
        self.log("info", "HINT: Power off phone completely, then plug USB cable in WITHOUT pressing any buttons.")

        if self.progress_callback:
            self.progress_callback(0, 100, "Waiting for MediaTek PreLoader USB VCOM... Plug USB now")

        try:
            from mtkclient.config.mtk_config import MtkConfig
            from mtkclient.Library.mtk_class import Mtk
            from mtkclient.Library.DA.mtk_da_handler import DaHandler
            from mtkclient.Library.Partitions.gpt import GptSettings

            config = MtkConfig(loglevel=logging.INFO, gui=None, guiprogress=None)
            config.gpt_settings = GptSettings(0, 0, 0)

            class ProgressProxy:
                def __init__(proxy_self, engine):
                    proxy_self.engine = engine
                    proxy_self._last_emit = 0.0

                def emit(proxy_self, pos, total=None):
                    if total is None or total <= 0:
                        total = getattr(proxy_self.engine, "_active_task_total_bytes", 0)
                    now = time.monotonic()
                    if pos > 0 and (total <= 0 or pos < total) and (now - proxy_self._last_emit) < 0.08:
                        return
                    proxy_self._last_emit = now

                    if total > 0:
                        pct = min(100, max(0, int((pos / total) * 100)))
                        curr_mb = pos / (1024 * 1024)
                        tot_mb = total / (1024 * 1024)
                        if tot_mb >= 1.0:
                            prog_str = f"{pct}% ({curr_mb:.1f} MB / {tot_mb:.1f} MB)"
                        else:
                            prog_str = f"{pct}% ({pos // 1024} KB / {total // 1024} KB)"
                    else:
                        pct = 0
                        prog_str = f"{pos // 1024} KB"

                    part_name = getattr(proxy_self.engine, "_current_partition_name", "")
                    part_idx = getattr(proxy_self.engine, "_current_partition_index", 0)
                    part_tot = getattr(proxy_self.engine, "_total_partitions", 0)

                    if part_name:
                        if part_tot > 1:
                            status_msg = f"Flashing [{part_name}] ({part_idx}/{part_tot}) • {prog_str}"
                        else:
                            status_msg = f"Transferring [{part_name}] • {prog_str}"
                    else:
                        status_msg = f"Transferring • {prog_str}"

                    if proxy_self.engine.progress_callback:
                        proxy_self.engine.progress_callback(pos, total if total > 0 else 100, status_msg)

            config.guiprogress = ProgressProxy(self)

            config.loader = gold_da
            config.preloader_filename = gold_pl
            if os.path.exists(gold_pl):
                with open(gold_pl, "rb") as f:
                    config.preloader = f.read()

            self.mtk = Mtk(config=config, loglevel=logging.INFO)
            self.da_handler = DaHandler(self.mtk, logging.INFO)

            root_logger = logging.getLogger()
            mtk_logger = logging.getLogger("mtkclient")
            mtk_logger.propagate = False
            for h in list(mtk_logger.handlers):
                if isinstance(h, MtkLogHandler):
                    mtk_logger.removeHandler(h)
            for h in list(root_logger.handlers):
                if isinstance(h, MtkLogHandler):
                    root_logger.removeHandler(h)

            log_handler = MtkLogHandler(self)
            mtk_logger.addHandler(log_handler)
            root_logger.addHandler(log_handler)

            connected_device = False
            prefer_serial = False

            while not self._cancel_requested:
                try:
                    if self.mtk.port.wait_for_device(max_attempts=1, wait=False, prefer_serial=prefer_serial):
                        if getattr(self.mtk.port.cdc, "connected", False):
                            if self.progress_callback:
                                self.progress_callback(10, 100, "PreLoader port detected! Initializing USB link...")
                            self.log("info", "PreLoader port detected! Running handshake...")
                            if self.progress_callback:
                                self.progress_callback(20, 100, "PreLoader port detected! Running handshake...")
                            if self.mtk.preloader.init(maxtries=1):
                                hwcode = getattr(self.mtk.config, "hwcode", 0)
                                hw_sub = getattr(self.mtk.config, "hw_sub_code", 0)
                                is_iot = getattr(self.mtk.config, "iot", False)
                                if is_iot or hwcode != SUPPORTED_HW_CODE or (hw_sub and hw_sub != SUPPORTED_HW_SUB_CODE):
                                    self.log(
                                        "error",
                                        f"Unsupported device rejected! Detected HW code {hex(hwcode)} "
                                        f"(sub {hex(hw_sub)}). This tool ONLY supports Xiaomi gold/iron "
                                        f"(Dimensity 6080 / MT6833 0x989)."
                                    )
                                    if self.progress_callback:
                                        self.progress_callback(0, 100, "Unsupported device rejected (gold/iron only)")
                                    try:
                                        self.mtk.port.close()
                                    except Exception:
                                        pass
                                    self.is_connected = False
                                    self.device_info.connected = False
                                    return False
                                connected_device = True
                                if self.progress_callback:
                                    self.progress_callback(30, 100, "PreLoader handshake accepted! Reading SoC info...")
                                break
                            else:
                                self.log("warning", "Handshake timed out; waiting for PreLoader port...")
                                if sys.platform.startswith("win32") or sys.platform.startswith("darwin"):
                                    prefer_serial = not prefer_serial
                                try:
                                    self.mtk.port.close()
                                except Exception:
                                    pass
                    else:
                        prefer_serial = False
                except Exception as e:
                    self.log("debug", f"Connect probe retry: {e}")

                if not self._cancel_requested:
                    time.sleep(0.03)

            if not connected_device or self._cancel_requested:
                self.log("warning", "Device connection cancelled or aborted.")
                try:
                    if self.mtk and hasattr(self.mtk, "port") and self.mtk.port:
                        self.mtk.port.close()
                except Exception:
                    pass
                return False

            self.log("success", "MediaTek PreLoader USB VCOM Port Detected!")

            port_name = getattr(self.mtk.port.cdc, "port", "MediaTek PreLoader USB VCOM")
            self.device_info.connected = True
            self.device_info.port = str(port_name)
            self.device_info.cpu = "Dimensity 6080"
            self.device_info.hw_code = hex(getattr(self.mtk.config, "hwcode", 0x989))
            self.device_info.hw_sub_code = hex(getattr(self.mtk.config, "hw_sub_code", 0x8a00))
            self.device_info.hw_ver = hex(getattr(self.mtk.config, "hwver", 0xca00))
            self.device_info.sw_ver = hex(getattr(self.mtk.config, "swver", 0x0))

            socid = getattr(self.mtk.config, "socid", b"")
            if socid and isinstance(socid, (bytes, bytearray)):
                self.device_info.soc_id = socid.hex().upper()
                self.log("success", f"SOC_ID detected: {self.device_info.soc_id}")
            elif isinstance(socid, str) and socid and socid != "-":
                self.device_info.soc_id = socid
                self.log("success", f"SOC_ID detected: {self.device_info.soc_id}")
            else:
                self.device_info.soc_id = ""

            tc = getattr(self.mtk.config, "target_config", {})
            if tc:
                self.device_info.sbc_enabled = bool(tc.get("sbc", True))
                self.device_info.sla_enabled = bool(tc.get("sla", True))
                self.device_info.daa_enabled = bool(tc.get("daa", True))
                self.log("info", f"Hardware Security: SBC={self.device_info.sbc_enabled}, SLA={self.device_info.sla_enabled}, DAA={self.device_info.daa_enabled}")

            if self.progress_callback:
                self.progress_callback(40, 100, f"Hardware Security verified: SBC={self.device_info.sbc_enabled}, SLA={self.device_info.sla_enabled}")

            if self.progress_callback:
                self.progress_callback(50, 100, "Uploading Stage 1 Download-Agent (0x200000)...")
            self.log("info", "Uploading Stage 1 Download-Agent (0x200000)...")
            self.mtk = self.da_handler.configure_da(self.mtk)
            if self.mtk is None or self.mtk.daloader is None:
                self.log("error", "Failed to configure DA stage!")
                return False

            if self.progress_callback:
                self.progress_callback(85, 100, "DA Stage 1 & Stage 2 uploaded successfully!")
            self.log("success", "DA Stage 1 & Stage 2 uploaded successfully!")
            self.log("success", "SLA Security Policy bypass accepted by hardware.")

            self.log("info", "Reading device storage configuration...")
            if self.progress_callback:
                self.progress_callback(90, 100, "Reading device storage configuration (UFS 2.2)...")
            storage_info = StorageInfo()
            try:
                daxflash = getattr(self.mtk.daloader.da, "daxflash", self.mtk.daloader.da)
                ufs_obj = getattr(daxflash, "ufs", getattr(self.mtk.daloader.daconfig.storage, "ufs", None))
                if ufs_obj and getattr(ufs_obj, "type", 0) != 0:
                    storage_info.storage_type = "UFS 2.2"
                    storage_info.block_size = getattr(ufs_obj, "block_size", 4096)
                    if hasattr(ufs_obj, "cid") and ufs_obj.cid:
                        cid_bytes = ufs_obj.cid
                        storage_info.vendor_id = hex(cid_bytes[0])
                        try:
                            storage_info.ufs_id = cid_bytes[2:].decode("ascii", errors="ignore").strip().replace("\x00", "")
                        except Exception:
                            storage_info.ufs_id = cid_bytes.hex()
                        storage_info.vendor_name = f"{storage_info.vendor_id} ({storage_info.ufs_id or 'Micron / UFS'})"
                    if getattr(ufs_obj, "lu0_size", 0) > 0:
                        cap_gb = ufs_obj.lu0_size / (1024 ** 3)
                        storage_info.userarea_size = f"{cap_gb:.2f} GB"
                self.device_info.storage = storage_info
                self.log("success", f"Storage detected: {storage_info.storage_type} (Capacity: {storage_info.userarea_size}, Blocksize: {hex(storage_info.block_size)})")
            except Exception as e:
                self.log("warning", f"Could not query storage parameters: {e}")

            if self.progress_callback:
                self.progress_callback(95, 100, "Reading GPT Partition Table from UFS storage...")
            self.log("info", "Reading GPT Partition Table from UFS storage...")
            partitions = self.refresh_partitions()
            if not partitions:
                self.log("warning", "GPT table empty or unreadable.")
            else:
                self.log("success", f"Successfully loaded {len(partitions)} GPT partitions!")

            active_slot = self.detect_active_slot()
            self.device_info.active_slot = active_slot
            self.log("info", f"Active boot slot: [{active_slot}]")

            if self.progress_callback:
                self.progress_callback(100, 100, f"Device Connected • {len(partitions)} GPT Partitions Loaded (Active slot: {active_slot})")

            self.is_connected = True
            return True

        except Exception as e:
            self.log("error", f"Connection failed with error: {str(e)}")
            import traceback
            self.log("debug", traceback.format_exc())
            self.is_connected = False
            return False

    def refresh_partitions(self) -> List[PartitionInfo]:
        if not self.mtk or not self.mtk.daloader:
            return []

        try:
            if not getattr(self.mtk.config, "gpt_settings", None):
                from mtkclient.Library.Partitions.gpt import GptSettings
                self.mtk.config.gpt_settings = GptSettings(0, 0, 0)

            data, guid_gpt = self.mtk.daloader.get_gpt()
            if not guid_gpt:
                return []

            entries = getattr(guid_gpt, "partentries", guid_gpt if isinstance(guid_gpt, list) else [])
            pagesize = getattr(guid_gpt, "sectorsize", getattr(self.mtk.config, "pagesize", 512))

            part_list = []
            for idx, part in enumerate(entries):
                name = getattr(part, "name", f"part_{idx}")
                start_lba = getattr(part, "sector", 0)
                if not start_lba and hasattr(part, "first_lba") and part.first_lba != 0:
                    start_lba = part.first_lba

                num_sectors = getattr(part, "sectors", 0)
                if not num_sectors and hasattr(part, "last_lba"):
                    if part.last_lba >= start_lba:
                        num_sectors = (part.last_lba - start_lba + 1)

                offset_bytes = start_lba * pagesize
                size_bytes = num_sectors * pagesize

                unique = getattr(part, "unique", b"")
                unique_str = unique.hex() if isinstance(unique, bytes) else str(unique)

                type_guid = getattr(part, "type", b"")
                type_str = type_guid.hex() if isinstance(type_guid, bytes) else str(type_guid)

                p_info = PartitionInfo(
                    index=idx + 1,
                    name=name,
                    start_sector=start_lba,
                    num_sectors=num_sectors,
                    offset_bytes=offset_bytes,
                    size_bytes=size_bytes,
                    unique_guid=unique_str,
                    type_guid=type_str,
                    is_active_slot=name.endswith("_a")
                )
                part_list.append(p_info)

            if not any(p.name.lower() == "frp" for p in part_list):
                frp_offset = 0x2B08000
                frp_size = 0x100000
                frp_part = PartitionInfo(
                    index=0,
                    name="frp",
                    start_sector=frp_offset // pagesize if pagesize else 11016,
                    num_sectors=frp_size // pagesize if pagesize else 256,
                    offset_bytes=frp_offset,
                    size_bytes=frp_size,
                    unique_guid="5f6a2c79-6617-4b85-02ac-c2975a14d2d7",
                    type_guid="EFI_BASIC_DATA",
                    is_active_slot=False
                )
                insert_idx = next(
                    (i for i, p in enumerate(part_list) if p.offset_bytes > frp_offset),
                    len(part_list)
                )
                part_list.insert(insert_idx, frp_part)

            boot1_size = 4 * 1024 * 1024
            boot2_size = 4 * 1024 * 1024
            try:
                st = getattr(self.mtk.daloader.daconfig, "storage", None)
                if st and hasattr(st, "ufs"):
                    if getattr(st.ufs, "lu1_size", 0) > 0:
                        boot1_size = st.ufs.lu1_size
                    if getattr(st.ufs, "lu2_size", 0) > 0:
                        boot2_size = st.ufs.lu2_size
                elif st and hasattr(st, "emmc"):
                    if getattr(st.emmc, "boot1_size", 0) > 0:
                        boot1_size = st.emmc.boot1_size
                    if getattr(st.emmc, "boot2_size", 0) > 0:
                        boot2_size = st.emmc.boot2_size
            except Exception:
                pass

            preloader_b = PartitionInfo(
                index=2,
                name="preloader_b",
                start_sector=0,
                num_sectors=boot2_size // pagesize,
                offset_bytes=0,
                size_bytes=boot2_size,
                unique_guid="UFS_BOOT2_LUN2",
                type_guid="BOOTLOADER_ROM",
                is_active_slot=False
            )
            preloader_a = PartitionInfo(
                index=1,
                name="preloader_a",
                start_sector=0,
                num_sectors=boot1_size // pagesize,
                offset_bytes=0,
                size_bytes=boot1_size,
                unique_guid="UFS_BOOT1_LUN1",
                type_guid="BOOTLOADER_ROM",
                is_active_slot=True
            )
            part_list.insert(0, preloader_b)
            part_list.insert(0, preloader_a)

            for i, p in enumerate(part_list):
                p.index = i + 1

            self.device_info.partitions = part_list
            return part_list
        except Exception as e:
            self.log("error", f"Failed to read GPT: {e}")
            import traceback
            self.log("debug", traceback.format_exc())
            return []

    def detect_active_slot(self) -> str:
        if not self.mtk or not self.mtk.daloader:
            return "a"
        try:
            target = next((p for p in self.device_info.partitions if p.name.lower() in ["misc", "para"]), None)
            if target:
                data = self.mtk.daloader.readflash(
                    addr=target.offset_bytes,
                    length=4096,
                    filename="",
                    parttype="user",
                    display=False
                )
                if data and len(data) >= 0x810:
                    sub = data[0x800:0x804]
                    if b"_b" in sub or b"slot_b" in sub or sub.startswith(b"b\x00"):
                        return "b"
                    if b"_a" in sub or b"slot_a" in sub or sub.startswith(b"a\x00"):
                        return "a"
                    magic = unpack("<I", data[0x800:0x804])[0]
                    if magic == 0x42435042:
                        prio0 = data[0x806]
                        prio1 = data[0x809]
                        if prio1 > prio0:
                            return "b"
                        return "a"
        except Exception as e:
            self.log("debug", f"Could not detect active slot from partition: {e}")
        return "a"

    def read_partition(self, part_name: str, out_filepath: str) -> bool:
        if not self.is_connected or not self.mtk or not self.mtk.daloader:
            self.log("error", "Device is not connected.")
            return False

        self._cancel_requested = False
        target_part = next((p for p in self.device_info.partitions if p.name.lower() == part_name.lower()), None)
        if not target_part:
            self.log("error", f"Partition '{part_name}' not found in GPT table!")
            return False

        self._active_task_total_bytes = target_part.size_bytes
        self._current_partition_name = target_part.name
        self._current_partition_index = 1
        self._total_partitions = 1

        self.log("info", f"Reading partition [{part_name}] ({target_part.human_size}) to: {out_filepath}")
        try:
            target_low = target_part.name.lower()
            if target_low in ["preloader", "preloader_a", "boot1", "lu1"]:
                parttype = "boot1"
                addr = 0
            elif target_low in ["preloader_b", "boot2", "lu2"]:
                parttype = "boot2"
                addr = 0
            else:
                parttype = "user"
                addr = target_part.offset_bytes
            length = target_part.size_bytes

            res = self.mtk.daloader.readflash(
                addr=addr,
                length=length,
                filename=out_filepath,
                parttype=parttype,
                display=True
            )
            if res:
                self.log("success", f"Successfully read [{part_name}] to {out_filepath}")
                return True
            else:
                self.log("error", f"Failed reading partition [{part_name}]")
                return False
        except Exception as e:
            self.log("error", f"Exception reading [{part_name}]: {e}")
            return False

    def write_partition(self, part_name: str, in_filepath: str) -> bool:
        if not self.is_connected or not self.mtk or not self.mtk.daloader:
            self.log("error", "Device is not connected.")
            return False

        self._cancel_requested = False
        if not os.path.exists(in_filepath):
            self.log("error", f"File not found: {in_filepath}")
            return False

        target_part = next((p for p in self.device_info.partitions if p.name.lower() == part_name.lower()), None)
        if not target_part:
            target_part = next((p for p in self.device_info.partitions if p.name.lower() == f"{part_name.lower()}_a"), None)

        if not target_part:
            self.log("error", f"Partition '{part_name}' not found in GPT table!")
            return False

        target_low = target_part.name.lower()
        try:
            file_size = os.path.getsize(in_filepath)

            if file_size > target_part.size_bytes:
                self.log("error", f"File size ({file_size} bytes) exceeds partition capacity ({target_part.size_bytes} bytes)!")
                return False

            self._active_task_total_bytes = file_size
            self._current_partition_name = target_part.name

            self.log("info", f"Writing [{os.path.basename(in_filepath)}] ({file_size} bytes) to partition [{target_part.name}]...")
            if target_low in ["preloader", "preloader_a", "boot1", "lu1"]:
                parttype = "boot1"
                addr = 0
                partname = "preloader"
            elif target_low in ["preloader_b", "boot2", "lu2"]:
                parttype = "boot2"
                addr = 0
                partname = "preloader_backup"
            else:
                parttype = "user"
                addr = target_part.offset_bytes
                partname = target_part.name

            res = self.mtk.daloader.writeflash(
                addr=addr,
                length=file_size,
                filename=in_filepath,
                offset=0,
                parttype=parttype,
                display=True,
                partname=partname
            )
            if res:
                self.log("success", f"Successfully flashed [{target_part.name}]!")
                return True
            else:
                self.log("error", f"Failed to flash [{target_part.name}]")
                return False
        except Exception as e:
            self.log("error", f"Exception writing [{target_part.name}]: {e}")
            return False

    def erase_partition(self, part_name: str) -> bool:
        if not self.is_connected or not self.mtk or not self.mtk.daloader:
            self.log("error", "Device is not connected.")
            return False

        target_part = next((p for p in self.device_info.partitions if p.name.lower() == part_name.lower()), None)
        if not target_part:
            self.log("error", f"Partition '{part_name}' not found!")
            return False

        self._active_task_total_bytes = target_part.size_bytes
        self._current_partition_name = target_part.name
        self._current_partition_index = 1
        self._total_partitions = 1

        self.log("warning", f"Formatting partition [{part_name}]...")
        try:
            target_low = target_part.name.lower()
            if target_low in ["preloader", "preloader_a", "boot1", "lu1"]:
                parttype = "boot1"
                addr = 0
                length = target_part.size_bytes
            elif target_low in ["preloader_b", "boot2", "lu2"]:
                parttype = "boot2"
                addr = 0
                length = target_part.size_bytes
            else:
                parttype = "user"
                addr = target_part.offset_bytes
                length = target_part.size_bytes

            res = self.mtk.daloader.formatflash(
                addr=addr,
                length=length,
                partitionname=part_name,
                parttype=parttype,
                display=True
            )
            if res:
                self.log("success", f"Partition [{part_name}] erased successfully!")
                return True
            else:
                self.log("error", f"Failed to erase [{part_name}]")
                return False
        except Exception as e:
            self.log("error", f"Exception erasing [{part_name}]: {e}")
            return False

    def flash_scatter_partitions(self, partitions: List[Dict[str, str]]) -> bool:
        if not self.is_connected or not self.mtk or not self.mtk.daloader:
            self.log("error", "Device is not connected.")
            return False

        self._cancel_requested = False
        success = True
        total = len(partitions)
        self._total_partitions = total

        self.log("info", f"Starting Firmware Download ({total} partitions)...")
        for idx, item in enumerate(partitions):
            if self._cancel_requested:
                self.log("warning", "Firmware flashing aborted by user.")
                return False

            part_name = item.get("part_name", "")
            file_path = item.get("file_path", "")

            if not file_path or not os.path.exists(file_path):
                self.log("warning", f"Skipping [{part_name}]: file not found ({file_path})")
                continue

            self._current_partition_index = idx + 1
            self._current_partition_name = part_name
            self.log("info", f"[{idx+1}/{total}] Flashing [{part_name}] <= {os.path.basename(file_path)}")
            ok = self.write_partition(part_name, file_path)
            if not ok:
                self.log("error", f"Failed flashing partition [{part_name}]!")
                success = False
                break

        if success and not self._cancel_requested:
            self.log("success", f"Firmware Flash Completed Successfully ({total} partitions written)!")
            return True
        return False

    def format_userdata_metadata_cache(self) -> bool:
        if not self.is_connected or not self.mtk or not self.mtk.daloader:
            self.log("error", "Device is not connected.")
            return False

        self.log("warning", "Starting Factory Reset: Formatting userdata, metadata & cache...")
        wipe_targets = ["userdata", "metadata", "cache"]
        success_count = 0

        for pname in wipe_targets:
            part = next((p for p in self.device_info.partitions if p.name.lower() == pname), None)
            if not part:
                self.log("info", f"Partition [{pname}] not found in GPT table (skipping).")
                continue

            self.log("info", f"Formatting [{part.name}] ({part.human_size})...")
            ok = self.erase_partition(part.name)
            if ok:
                self.log("success", f"Successfully formatted [{part.name}]!")
                success_count += 1
            else:
                self.log("error", f"Failed formatting [{part.name}]")

        if success_count > 0:
            self.log("success", f"Factory Reset Completed: {success_count} partition(s) successfully formatted!")
            return True
        else:
            self.log("error", "Failed to format any wipe partitions.")
            return False

    def _flash_preloader_both_slots(self) -> bool:
        gold_pl = resolve_gold_preloader()
        if not gold_pl or not os.path.exists(gold_pl):
            self.log("error", f"Bundled preloader binary not found: {gold_pl}")
            return False

        part_names = {p.name.lower() for p in self.device_info.partitions}
        slots = [s for s in ("preloader_a", "preloader_b") if s in part_names]
        if not slots:
            slots = ["preloader"] if "preloader" in part_names else ["preloader_a", "preloader_b"]

        for slot in slots:
            if not self.write_partition(slot, gold_pl):
                self.log("error", f"Failed to flash Preloader to [{slot}]!")
                return False
        self.log("success", f"Preloader flashed successfully to {', '.join(slots)}.")
        return True

    def _flash_lk_both_slots(self, lk_filepath: str, label: str = "LK") -> bool:
        if not lk_filepath or not os.path.exists(lk_filepath):
            self.log("error", f"{label} image not found: {lk_filepath}")
            return False

        part_names = {p.name.lower() for p in self.device_info.partitions}
        slots = [s for s in ("lk_a", "lk_b") if s in part_names]
        if not slots and "lk" in part_names:
            slots = ["lk"]
        if not slots:
            self.log("error", "No LK partitions (lk_a/lk_b/lk) found in GPT table!")
            return False

        for slot in slots:
            if not self.write_partition(slot, lk_filepath):
                self.log("error", f"Failed to flash {label} to [{slot}]!")
                return False
        return True

    def _wipe_userdata_and_metadata(self) -> bool:
        part_names = {p.name.lower(): p.name for p in self.device_info.partitions}
        targets = [part_names[n] for n in ("userdata", "metadata") if n in part_names]
        if not targets:
            self.log("error", "Neither userdata nor metadata partition found in GPT table!")
            return False

        for pname in targets:
            if not self.erase_partition(pname):
                self.log("error", f"Failed to wipe partition [{pname}]!")
                return False
        return True

    def unlock_bootloader(self) -> bool:
        self.log("info", "Starting Instant Bootloader Unlock ...")
        if not (self.is_connected and self.mtk and self.mtk.daloader):
            self.log("error", "Device must be connected in Preloader/DA mode first to flash Preloader, LK, and wipe data.")
            return False

        self._cancel_requested = False
        gold_lk = resolve_gold_lk()
        if not gold_lk or not os.path.exists(gold_lk):
            self.log("error", f"Bundled lk.img not found: {gold_lk}")
            return False

        if not self._flash_preloader_both_slots():
            return False

        if not self._flash_lk_both_slots(gold_lk, label="Unlocked LK (lk.img)"):
            return False

        if not self._wipe_userdata_and_metadata():
            return False

        self.log("success", "Instant Bootloader Unlock completed !")
        return True

    def lock_bootloader(self) -> bool:
        self.log("info", "Starting Spoof Lock State ...")
        if not (self.is_connected and self.mtk and self.mtk.daloader):
            self.log("error", "Device must be connected in Preloader/DA mode first to flash Preloader, gold-kaeru.bin, and wipe data.")
            return False

        self._cancel_requested = False
        gold_kaeru = resolve_gold_kaeru()
        if not gold_kaeru or not os.path.exists(gold_kaeru):
            self.log("error", f"Bundled gold-kaeru.bin not found: {gold_kaeru}")
            return False

        if not self._flash_preloader_both_slots():
            return False

        if not self._flash_lk_both_slots(gold_kaeru, label="Kaeru LK (gold-kaeru.bin)"):
            return False

        if not self._wipe_userdata_and_metadata():
            return False

        self.log("success", "Spoof Lock State completed !")
        return True

    def _write_misc_bcb_command(self, command: bytes, only_if_present: bool = False) -> bool:
        target = next((p for p in self.device_info.partitions if p.name.lower() in ["misc", "para"]), None)
        if not target:
            msg = "Neither misc nor para partition found in GPT table."
            if only_if_present:
                self.log("warning", f"{msg} Skipping BCB clear.")
            else:
                self.log("error", msg)
            return False

        buf_len = max(4096, getattr(self.device_info.storage, "block_size", 4096) or 4096)
        data = self.mtk.daloader.readflash(
            addr=target.offset_bytes,
            length=buf_len,
            filename="",
            parttype="user",
            display=False,
        )
        if not data or len(data) < 2048:
            self.log("error", f"Failed to read BCB header from [{target.name}] partition.")
            return False

        cur_cmd = bytes(data[:32]).split(b"\x00", 1)[0]
        if only_if_present and not (
            cur_cmd in (b"boot-recovery", b"boot-fastboot") or cur_cmd.startswith(b"bootonce-")
        ):
            return True

        buf = bytearray(data)
        buf[0:32] = command[:31].ljust(32, b"\x00")
        ok = self.mtk.daloader.writeflash(
            addr=target.offset_bytes,
            length=len(buf),
            wdata=bytes(buf),
            parttype="user",
            display=False,
            partname="",
        )
        if not ok:
            self.log("error", f"Failed to write BCB command to [{target.name}] partition.")
            return False
        cmd_desc = command.decode("ascii", errors="ignore") or "<cleared>"
        self.log("info", f"Updated [{target.name}] BCB command to '{cmd_desc}'.")
        return True

    def reboot_device(self, mode: str = "system") -> bool:
        mode = (mode or "system").strip().lower()
        if mode not in ("fastboot", "fastbootd", "recovery", "system"):
            self.log("error", f"Unsupported reboot mode: {mode}")
            return False

        if not (self.is_connected and self.mtk and self.mtk.daloader and self.da_handler):
            self.log("error", "Device is not connected.")
            return False

        self._cancel_requested = False

        from mtkclient.Library.DA.mtk_daloader import DAloader
        from mtkclient.Library.meta import META

        label_map = {
            "fastboot": "Fastboot",
            "fastbootd": "Fastbootd",
            "recovery": "Recovery",
            "system": "System",
        }
        label = label_map[mode]
        self.log("info", f"Preparing to reboot device to {label}...")
        if self.progress_callback:
            self.progress_callback(25, 100, f"Preparing reboot to {label}...")

        shutdown_invoked = False
        try:
            if mode == "recovery":
                if not self._write_misc_bcb_command(b"boot-recovery"):
                    return False
                if self.progress_callback:
                    self.progress_callback(70, 100, "Sending DA reboot command (Recovery)...")
                shutdown_invoked = True
                ok = self.da_handler.reboot(self.mtk, bootmode=DAloader.ShutDownModes.HOME_SCREEN)
            elif mode == "fastbootd":
                if not self._write_misc_bcb_command(b"boot-fastboot"):
                    return False
                if self.progress_callback:
                    self.progress_callback(70, 100, "Sending DA reboot command (Fastbootd)...")
                shutdown_invoked = True
                ok = self.da_handler.reboot(self.mtk, bootmode=DAloader.ShutDownModes.HOME_SCREEN)
            elif mode == "system":
                self._write_misc_bcb_command(b"", only_if_present=True)
                if self.progress_callback:
                    self.progress_callback(70, 100, "Sending DA reboot command (System)...")
                shutdown_invoked = True
                ok = self.da_handler.reboot(self.mtk, bootmode=DAloader.ShutDownModes.HOME_SCREEN)
            else:
                self._write_misc_bcb_command(b"", only_if_present=True)
                if self.progress_callback:
                    self.progress_callback(45, 100, "Sending DA fastboot reboot command...")
                shutdown_invoked = True
                ok = self.da_handler.reboot(self.mtk, bootmode=DAloader.ShutDownModes.FASTBOOT)
                if ok and not self._cancel_requested:
                    if self.progress_callback:
                        self.progress_callback(60, 100, "Rebooting to Fastboot (waiting for PreLoader handshake)...")
                    for _ in range(8):
                        if self._cancel_requested:
                            break
                        time.sleep(0.05)
                    if not self._cancel_requested:
                        meta = META(self.mtk, logging.INFO)
                        if meta.init(
                            META.Mode.FASTBOOT.value,
                            timeout_s=8.0,
                            cancel_check=lambda: self._cancel_requested,
                        ):
                            self.log("success", "PreLoader accepted FASTBOOT handshake (TOOBTSAF) — booting into Fastboot mode!")
                        elif not self._cancel_requested:
                            self.log(
                                "info",
                                "DA fastboot reboot command sent. If the phone did not enter Fastboot automatically, hold Volume Down while it boots."
                            )

            if ok:
                self.log("success", f"Reboot command ({label}) sent successfully!")
                if self.progress_callback:
                    self.progress_callback(100, 100, f"Reboot command sent ({label})")
            else:
                self.log("error", f"Failed to send DA reboot command ({label}).")
            return bool(ok)
        except Exception as e:
            self.log("error", f"Exception during reboot ({label}): {e}")
            return False
        finally:
            if shutdown_invoked:
                self.is_connected = False
                self.device_info.connected = False
                try:
                    if self.mtk and hasattr(self.mtk, "port") and self.mtk.port:
                        self.mtk.port.close(reset=False)
                except Exception:
                    pass

    def disconnect(self, mark_cancelled: bool = True):
        if mark_cancelled:
            self._cancel_requested = True
        try:
            if self.mtk and hasattr(self.mtk, "port") and self.mtk.port:
                if hasattr(self.mtk.port, "cdc") and self.mtk.port.cdc:
                    self.mtk.port.cdc.connected = False
                    try:
                        self.mtk.port.cdc.close()
                    except Exception:
                        pass
                if hasattr(self.mtk.port, "serial") and self.mtk.port.serial:
                    try:
                        self.mtk.port.serial.reset_input_buffer()
                        self.mtk.port.serial.reset_output_buffer()
                        self.mtk.port.serial.close()
                    except Exception:
                        pass
        except Exception:
            pass
        self.is_connected = False
        self.device_info.connected = False
        self.log("info", "Disconnected from device.")
