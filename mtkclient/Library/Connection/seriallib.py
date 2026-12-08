import time
import sys
import logging
from queue import Queue

import serial
import serial.tools.list_ports
import inspect
from mtkclient.Library.Connection.devicehandler import DeviceClass

if sys.platform != "win32":
    import termios


def _reset_input_buffer():
    return


def _reset_input_buffer_org(self):
    if sys.platform != "win32":
        return termios.tcflush(self.fd, termios.TCIFLUSH)


class SerialClass(DeviceClass):

    def __init__(self, loglevel=logging.INFO, portconfig=None, devclass=-1):
        super().__init__(loglevel, portconfig, devclass)
        self.is_serial = True
        self.device = None
        self.portname = "DETECT"
        self.port = None
        self.vid = None
        self.pid = None
        self._port_ids = {}
        self.queue = Queue()

    def connect(self, ep_in=-1, ep_out=-1):
        if self.connected:
            self.close()
            self.connected = False

        ports = self.detectdevices()
        if ports:
            if self.portname != "DETECT":
                if self.portname not in ports:
                    self.info("{} not in detected ports: {}".format(self.portname, ports))
                    return False
                port = ports[ports.index(self.portname)]
            else:
                port = ports[0]
            self.debug("Got port: {}, initializing".format(port))
            try:
                self.device = serial.Serial(port=port, baudrate=921600, bytesize=serial.EIGHTBITS,
                                            parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                                            timeout=0.5, write_timeout=0.5,
                                            xonxoff=False, dsrdtr=False, rtscts=False)
            except Exception:
                self.device = serial.Serial(port=port, baudrate=115200, bytesize=serial.EIGHTBITS,
                                            parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                                            timeout=0.5, write_timeout=0.5,
                                            xonxoff=False, dsrdtr=False, rtscts=False)
            self.portname = port
            self.port = port
            self.vid, self.pid = self._port_ids.get(port, (None, None))
        else:
            return False
        self.device._reset_input_buffer = _reset_input_buffer
        try:
            if not self.device.is_open:
                self.device.open()
        except Exception as e:
            self.debug(e)
        self.device._reset_input_buffer = _reset_input_buffer_org
        self.connected = bool(self.device and self.device.is_open)
        return self.connected

    def setportname(self, portname: str):
        self.portname = portname

    def set_fast_mode(self, enabled):
        pass

    def change_baud(self):
        print("Changing Baudrate")
        self.write(b'\xD2' + b'\x02' + b'\x01')
        self.read(1)
        self.write(b'\x5a')
        self.device.baudrate = 460800
        time.sleep(0.2)
        for i in range(10):
            self.write(b'\xc0')
            self.read(1)
            time.sleep(0.02)
        self.write(b'\x5a')
        self.read(1)

    def close(self, reset=False):
        if self.connected:
            self.device.close()
            del self.device
            self.device = None
            self.connected = False

    def detectdevices(self):
        ids = []
        self._port_ids = {}
        is_darwin = sys.platform.startswith('darwin')
        for port in serial.tools.list_ports.comports():
            if is_darwin and port.device.startswith('/dev/tty.'):
                continue
            for usbid in self.portconfig:
                if port.vid == usbid and port.pid in self.portconfig[usbid]:
                    self.info(f"Detected {hex(port.vid)}:{hex(port.pid)} device at: {port.device}")
                    if port.device not in ids:
                        ids.append(port.device)
                        self._port_ids[port.device] = (port.vid, port.pid)
                elif ("ttyUSB" in port.device or "ttyACM" in port.device or "cu.usbmodem" in port.device) and port.vid == usbid:
                    if port.device not in ids:
                        ids.append(port.device)
                        self._port_ids[port.device] = (port.vid, port.pid)
        return sorted(ids)

    def set_line_coding(self, baudrate=None, parity=0, databits=8, stopbits=1):
        try:
            if baudrate is not None:
                self.device.baudrate = baudrate
            self.device.parity = serial.PARITY_NONE if parity == 0 else parity
            self.device.stopbits = stopbits
            self.device.bytesize = databits
        except Exception:
            pass
        self.debug("Linecoding set")

    def setbreak(self):
        self.device.send_break()
        self.debug("Break set")

    def setcontrollinestate(self, rts=None, dtr=None, is_ftdi=False):
        if rts is not None:
            self.device.rts = bool(rts)
        if dtr is not None:
            self.device.dtr = bool(dtr)
        self.debug("Linecoding set")

    def write(self, command, pktsize=None):
        if pktsize is None:
            pktsize = 16384
        if isinstance(command, str):
            command = bytes(command, 'utf-8')
        pos = 0
        if command == b'':
            try:
                self.device.write(b'')
            except Exception as err:
                error = str(err)
                if "timeout" in error:
                    try:
                        self.device.write(b'')
                    except Exception as err:
                        self.debug(str(err))
                        return False
                return True
        else:
            i = 0
            while pos < len(command):
                try:
                    ctr = self.device.write(command[pos:pos + pktsize])
                    if ctr <= 0:
                        self.info(ctr)
                    pos += pktsize
                except Exception as err:
                    self.debug(str(err))
                    i += 1
                    if i == 3:
                        return False
                    pass
        self.verify_data(bytearray(command), "TX:")
        return True

    def read(self, length=None, timeout=-1):
        if timeout == -1:
            timeout = self.timeout
        if length is None:
            length = self.device.in_waiting
            if length == 0:
                return b""
        return self.usbread(resplen=length, maxtimeout=timeout)

    def get_device(self):
        return self.device

    def get_read_packetsize(self):
        return 0x200

    def get_write_packetsize(self):
        return 0x200

    def flush(self):
        if self.get_device() is not None:
            return self.device.flush()
        return None

    def usbread(self, resplen=None, maxtimeout=0, timeout=0, w_max_packet_size=None):
        if timeout == 0 and maxtimeout != 0:
            timeout = maxtimeout / 1000
        if timeout < 0.02:
            timeout = 0.02
        if resplen is None:
            resplen = self.device.in_waiting

        retry_empty_reads = resplen is not None and resplen > 1
        read_deadline = (
            time.monotonic() + max(timeout, 0.25)
            if retry_empty_reads
            else None
        )
        read_timeout = (
            min(timeout, 0.05)
            if retry_empty_reads
            else timeout
        )
        res = bytearray()
        loglevel = self.loglevel
        if self.device is None:
            return b""
        self.device.timeout = read_timeout
        epr = self.device.read
        q = self.queue
        extend = res.extend
        bytestoread = resplen
        while bytestoread:
            bytestoread = resplen - len(res) if len(res) < resplen else 0
            if not q.empty():
                data = q.get(bytestoread)
                extend(data)
            if bytestoread <= 0:
                break
            try:
                val = epr(bytestoread)
                if len(val) == 0:
                    if (
                        retry_empty_reads
                        and time.monotonic() < read_deadline
                    ):
                        time.sleep(0.005)
                        continue
                    break
                if len(val) > bytestoread:
                    self.warning("Buffer overflow")
                    q.put(val[bytestoread:])
                    extend(val[:bytestoread])
                else:
                    extend(val)
            except Exception as e:
                error = str(e)
                if "timed out" in error:
                    if timeout is None:
                        return b""
                    self.debug("Timed out")
                    if timeout == 10:
                        return b""
                    timeout += 1
                    pass
                elif "Overflow" in error:
                    self.error("USB Overflow")
                    return b""
                else:
                    self.info(repr(e))
                    return b""

        if loglevel == logging.DEBUG:
            self.debug("SERIAL " + inspect.currentframe().f_back.f_code.co_name + ": length(" + hex(resplen) + ")")
            if self.loglevel == logging.DEBUG:
                self.verify_data(res[:resplen], "RX:")
        return res[:resplen]

    def usbwrite(self, data, pktsize=None):
        if pktsize is None:
            pktsize = len(data)
        res = self.write(data, pktsize)
        self.device.flush()
        return res

    def usbreadwrite(self, data, resplen):
        self.usbwrite(data)
        self.device.flush()
        res = self.usbread(resplen)
        return res
