import json
import logging
import os
import hashlib
from binascii import hexlify

from mtkclient.Library.gui_utils import LogBase, logsetup, progress
from mtkclient.Library.error import ErrorHandler
from mtkclient.Library.DA.daconfig import DAconfig
from mtkclient.Library.DA.xflash.xflash_lib import DAXFlash
from mtkclient.config.brom_config import DAmodes
from mtkclient.Library.DA.xflash.extension.xflash import XFlashExt
from mtkclient.Library.settings import HwParam


class DAloader(metaclass=LogBase):
    def __init__(self, mtk, loglevel=logging.INFO):
        self.patch = False
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(self, self.__logger,
                                                                                  loglevel, mtk.config.gui)
        self.mtk = mtk
        self.config = mtk.config
        self.loglevel = loglevel
        self.eh = ErrorHandler()
        self.config = self.mtk.config
        self.usbwrite = self.mtk.port.usbwrite
        self.usbread = self.mtk.port.usbread
        self.echo = self.mtk.port.echo
        self.rbyte = self.mtk.port.rbyte
        self.rdword = self.mtk.port.rdword
        self.rword = self.mtk.port.rword
        self.daconfig = DAconfig(mtk=self.mtk, loader=self.mtk.config.loader,
                                 preloader=self.mtk.config.preloader, loglevel=loglevel)
        self.xft = None
        self.da = None
        self.flashmode = DAmodes.XFLASH

    def writestate(self):
        config = {
            "flashmode": "XFLASH",
            "patched": self.mtk.daloader.patch,
            "hwcode": self.config.hwcode,
        }
        if self.config.meid is not None:
            config["meid"] = hexlify(self.config.meid).decode('utf-8')
        if self.config.socid is not None:
            config["socid"] = hexlify(self.config.socid).decode('utf-8')
        config["flashtype"] = self.daconfig.storage.flashtype
        config["flashsize"] = self.daconfig.storage.flashsize
        config["target_config"] = self.config.target_config
        if not os.path.exists(self.mtk.config.hwparam_path):
            os.mkdir(self.mtk.config.hwparam_path)
        open(os.path.join(self.mtk.config.hwparam_path, ".state"), "w").write(json.dumps(config))

    def compute_hash_pos(self, da1, da2, da1sig_len, da2sig_len, v6=False):
        hashlen = len(da2) - da2sig_len
        hashmode, idx = self.calc_da_hash(da1, da2[:hashlen])
        if idx == -1:
            hashlen = len(da2)
            hashmode, idx = self.calc_da_hash(da1, da2[:hashlen])
            if idx == -1:
                hashlen = len(da2) - da2sig_len
                idx, hashmode = self.find_da_hash_v5(da1)
                if idx == -1:
                    self.error("Hash computation failed.")
                    return None, None, None
            return idx, hashmode, hashlen
        return idx, hashmode, hashlen

    def find_da_hash_v5(self, da1):
        idx1 = da1.find(b"MMU MAP: VA")
        if idx1 != -1:
            hashed = da1[idx1 - 0x30:idx1]
            if hashed[-4:] == b"\x00\x00\x00\x00":
                self.debug(f"SHA256({hashed[:0x20].hex()})")
                return idx1 - 0x30, 2
            else:
                self.debug(f"SHA1({hashed[-0x14:].hex()})")
                return idx1 - 0x14, 1
        else:
            self.debug("Error: No hash found")
        return -1, -1

    @staticmethod
    def calc_da_hash(da1, da2):
        hashdigestmd5 = hashlib.md5(da2).digest()
        hashdigest = hashlib.sha1(da2).digest()
        hashdigest256 = hashlib.sha256(da2).digest()
        idx = da1.find(hashdigestmd5)
        hashmode = 0
        if idx == -1:
            idx = da1.find(hashdigest)
            hashmode = 1
            if idx == -1:
                idx = da1.find(hashdigest256)
                hashmode = 2
                if idx == -1:
                    hashmode = -1
        return hashmode, idx

    @staticmethod
    def fix_hash(da1, da2, hashpos, hashmode, hashlen):
        da1 = bytearray(da1)
        dahash = None
        if hashmode == 0:
            dahash = hashlib.md5(da2[:hashlen]).digest()
        elif hashmode == 1:
            dahash = hashlib.sha1(da2[:hashlen]).digest()
        elif hashmode == 2:
            dahash = hashlib.sha256(da2[:hashlen]).digest()
        else:
            return da1
        orighash = da1[hashpos:hashpos + len(dahash)]
        _ = orighash
        da1[hashpos:hashpos + len(dahash)] = dahash
        return da1

    def reinit(self):
        if os.path.exists(os.path.join(self.mtk.config.hwparam_path, ".state")):
            config = json.loads(open(os.path.join(self.mtk.config.hwparam_path, ".state"), "r").read())
            self.config.hwcode = config["hwcode"]
            meid_val = None
            if hasattr(config, 'meid') and config.meid is not None:
                self.config.meid = bytes.fromhex(config["meid"])
                meid_val = self.config.meid.hex()
            if "socid" in config:
                self.config.socid = bytes.fromhex(config["socid"])
            self.config.hwparam = HwParam(self.mtk.config, meid_val, self.mtk.config.hwparam_path)
            self.mtk.config.chipconfig.damode = DAmodes.XFLASH
            self.flashmode = DAmodes.XFLASH
            self.config.init_hwcode(self.config.hwcode)
            self.da = DAXFlash(self.mtk, self.daconfig, self.loglevel)
            self.da.config.target_config = config["target_config"]
            self.daconfig.storage.flashtype = config["flashtype"]
            self.daconfig.storage.flashsize = config["flashsize"]
            self.da.reinit()
            self.xft = XFlashExt(self.mtk, self.da, self.loglevel)
            if "patched" in config:
                self.mtk.daloader.patch = config["patched"]
            return True
        return False

    def patch_da2(self, da2):
        return self.xft.patch_da2(da2)

    def set_da(self):
        self.flashmode = DAmodes.XFLASH
        self.da = DAXFlash(self.mtk, self.daconfig, self.loglevel)
        self.da.patch = self.patch
        self.xft = XFlashExt(self.mtk, self.da, self.loglevel)

    def setmetamode(self, porttype: str):
        self.da = DAXFlash(self.mtk, self.daconfig, self.loglevel)
        if porttype not in ["off", "usb", "uart"]:
            self.error('Only "off","usb" or "uart" are allowed.')
        if self.da.set_meta(porttype):
            self.info(f"Successfully set meta mode to {porttype}")
            return True
        self.error("Setting meta mode in xflash failed.")
        return False

    def detect_partition(self, partitionname, parttype=None):
        fpartitions = []
        data, guid_gpt = self.da.partition.get_gpt(self.mtk.config.gpt_settings, parttype)
        if guid_gpt is None:
            return [False, fpartitions]
        for partition in guid_gpt.partentries:
            fpartitions.append(partition)
            if partition.name.lower() == partitionname.lower():
                return [True, partition]
        return [False, fpartitions]

    def get_partition_data(self, parttype=None):
        fpartitions = []
        data, guid_gpt = self.da.partition.get_gpt(self.mtk.config.gpt_settings, parttype)
        if guid_gpt is None:
            return [False, fpartitions]
        return guid_gpt.partentries

    def get_gpt(self, parttype=None) -> tuple:
        data, guid_gpt = self.da.partition.get_gpt(self.mtk.config.gpt_settings, parttype)
        return data, guid_gpt

    def upload(self):
        return self.da.upload_da1()

    class ShutDownModes:
        NORMAL = 0
        HOME_SCREEN = 1
        FASTBOOT = 2

    def shutdown(self, bootmode=ShutDownModes.NORMAL):
        return self.da.shutdown(async_mode=0, dl_bit=0, bootmode=bootmode)

    def upload_da(self, preloader=None):
        try:
            from core.gold_resolver import resolve_gold_preloader
            gold_pl = resolve_gold_preloader(self.daconfig.pathconfig)
        except Exception:
            gold_pl = os.path.join(self.daconfig.pathconfig.get_loader_path(), "Preloader", "preloader_gold.bin")
        if preloader is None and (self.config.hwcode in [0x989, 0x8a00] or getattr(self.config.chipconfig, "dacode", None) == 0x6833):
            preloader = gold_pl
        self.daconfig.setup()
        self.daconfig.extract_emi(preloader)
        self.set_da()
        return self.da.upload_da()

    def boot_to(self, addr, data, display=True, timeout=0.5):
        if self.da.boot_to(addr, data, display=display):
            return True
        return False

    def writeflash(self, addr, length, filename: str = "", offset=0, parttype=None, wdata=None, display=True, partname: str = ""):
        return self.da.writeflash(addr=addr, length=length, filename=filename, offset=offset,
                                  parttype=parttype, wdata=wdata, display=display, partname=partname)

    def formatflash(self, addr, length, partitionname: str = "", parttype=None, display=True):
        return self.da.formatflash(addr=addr, length=length, parttype=parttype, display=display)

    def readflash(self, addr, length, filename, parttype, display=True):
        return self.da.readflash(addr=addr, length=length, filename=filename, parttype=parttype, display=display)

    def get_packet_length(self):
        pt = self.da.get_packet_length()
        return pt.read_packet_length

    def peek(self, addr: int, length: int, registers: bool = True):
        if registers:
            return self.peek_reg(addr=addr, length=length)
        return self.xft.custom_read(addr=addr, length=length, registers=registers)

    def peek_reg(self, addr: int, length: int):
        if length <= 0:
            return b""
        aligned_addr = addr & ~0x3
        addr_offset = addr - aligned_addr
        aligned_length = (addr_offset + length + 3) & ~0x3
        data = self.xft.custom_read_reg(addr=aligned_addr, length=aligned_length)
        return data[addr_offset:addr_offset + length]

    def dump_brom(self, filename):
        rm = self.xft.readmem
        with open(filename, "wb") as wf:
            length = 0x200000
            pg = progress(total=length, prefix="Dump")
            for addr in range(0x0, length, 0x40):
                tmp = rm(addr, 0x10)
                pg.update(0x40)
                dtmp = b"".join([int.to_bytes(val, 4, 'little') for val in tmp])
                wf.write(dtmp)
            pg.done()

    def partition_table_category(self):
        return "GPT"

    def poke(self, addr: int, data: bytes or bytearray, registers: bool = False):
        if registers:
            return self.xft.custom_writeregister(addr=addr, data=data)
        return self.xft.custom_write(addr=addr, data=data)

    def keys(self):
        return self.xft.generate_keys()

    def keyserver(self):
        return self.xft.keyserver()

    def readfuses(self):
        pass

    def is_patched(self):
        return self.da.patch

    def seccfg(self, lockflag, critical=False):
        return self.xft.seccfg(lockflag, critical=critical)

    def nvitem(self, data=None, filename=None, encrypt=False, otp=None, seed=None, aeskey=None, display: bool = True):
        if data:
            return self.xft.nvitem(data=data,
                                   encrypt=encrypt,
                                   otp=otp,
                                   seed=seed,
                                   aeskey=aeskey,
                                   display=display)
        elif filename != "":
            with open(filename, "rb") as rf:
                return self.xft.nvitem(data=rf.read(),
                                       encrypt=encrypt,
                                       otp=otp,
                                       seed=seed,
                                       aeskey=aeskey,
                                       display=display)

    def encrypt_nvitem(self, filename=None, otp=None, seed=None, aeskey=None):
        return False

    def str_to_int(self, arg):
        if arg is None:
            return 0
        if isinstance(arg, int):
            return arg
        if isinstance(arg, str):
            if "0x" in arg:
                return int(arg, 16)
            else:
                return int(arg, 10)
        elif isinstance(arg, (bytes, bytearray)):
            return int.from_bytes(arg, 'little')
        return 0

    def read_rpmb(self, filename=None, sector: str = None, sectors: str = None):
        sector = self.str_to_int(sector)
        sectors = self.str_to_int(sectors)
        return self.xft.read_rpmb(filename, sector, sectors)

    def write_rpmb(self, filename=None, sector: int = 0, sectors: int = None):
        sector = self.str_to_int(sector)
        sectors = self.str_to_int(sectors)
        return self.xft.write_rpmb(filename, sector, sectors)

    def erase_rpmb(self, sector: int = 0, sectors: int = None):
        sector = self.str_to_int(sector)
        sectors = self.str_to_int(sectors)
        return self.xft.erase_rpmb(sector, sectors)

    def auth_rpmb(self, rpmbkey: bytes = None):
        return self.xft.auth_rpmb(rpmbkey)
