import logging
import os
from struct import unpack

from mtkclient.Library.DA.storage import Storage
from mtkclient.Library.gui_utils import LogBase, logsetup, structhelper_io
from mtkclient.config.payloads import PathConfig
from mtkclient.config.brom_config import DAmodes


class EntryRegion:
    m_buf = None
    m_len = None
    m_start_addr = None
    m_start_offset = None
    m_sig_len = None

    def __init__(self, data):
        sh = structhelper_io(data)
        self.m_buf = sh.dword()
        self.m_len = sh.dword()
        self.m_start_addr = sh.dword()
        self.m_start_offset = sh.dword()
        self.m_sig_len = sh.dword()

    def __repr__(self):
        return f"Buf:{hex(self.m_buf)},Len:{hex(self.m_len)},Addr:{hex(self.m_start_addr)}," + \
            f"Offset:{hex(self.m_start_offset)},Sig:{hex(self.m_sig_len)}"


class DA:
    v6 = False
    loader = None
    magic = 0
    hw_code = 0
    hw_sub_code = 0
    hw_version = 0
    sw_version = 0
    pagesize = 512
    entry_region_index = 1
    entry_region_count = 0
    region = []

    def __init__(self, data, old_ldr: bool = False, v6: bool = False):
        self.loader = None
        self.v6 = v6
        sh = structhelper_io(data)
        self.magic = sh.short()
        self.hw_code = sh.short()
        self.hw_sub_code = sh.short()
        self.hw_version = sh.short()
        if not old_ldr:
            self.sw_version = sh.short()
            self.reserved1 = sh.short()
        self.pagesize = sh.short()
        self.reserved3 = sh.short()
        self.entry_region_index = sh.short()
        self.entry_region_count = sh.short()
        self.region = []
        for _ in range(self.entry_region_count):
            entry_tmp = EntryRegion(sh.bytes(20))
            self.region.append(entry_tmp)
        self.old_ldr = old_ldr

    def setfilename(self, loaderfilename: str):
        self.loader = loaderfilename

    def __repr__(self):
        info = f"HWCode:{hex(self.hw_code)},HWSubCode:{hex(self.hw_sub_code)}," + \
               f"HWVer:{hex(self.hw_version)},SWVer:{hex(self.sw_version)}"
        return info


class DAconfig(metaclass=LogBase):
    def __init__(self, mtk, loader=None, preloader: bytes = None, loglevel=logging.INFO):
        self.emi = None
        self.emiver = 0
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(self, self.__logger,
                                                                                  loglevel, mtk.config.gui)
        self.mtk = mtk
        self.pathconfig = PathConfig()
        self.config = self.mtk.config
        self.usbwrite = self.mtk.port.usbwrite
        self.usbread = self.mtk.port.usbread
        self.storage = Storage(mtk, self, loglevel)
        self.reconnect = self.config.reconnect
        self.uartloglevel = self.config.uartloglevel
        self.logchannel = self.config.logchannel
        self.sparesize = 0
        self.readsize = 0
        self.pagesize = 512
        self.da_loader = None
        self.da2 = None
        self.dasetup = {}
        self.loader = loader

        if (self.config.hwcode in [0x989, 0x8a00] or getattr(self.config.chipconfig, "dacode", None) == 0x6833):
            from core.gold_resolver import resolve_gold_preloader, resolve_gold_da
            gold_pl = resolve_gold_preloader(self.pathconfig)
            gold_da = resolve_gold_da(self.pathconfig)
            if preloader is None and os.path.exists(gold_pl):
                preloader = gold_pl
            if loader is None and os.path.exists(gold_da):
                loader = gold_da
                self.loader = loader

        self.extract_emi(preloader)
        self.blver = None
        self.bromver = None

        if loader is None:
            loaders = []
            for root, dirs, files in os.walk(self.pathconfig.get_loader_path(), topdown=False):
                for file in files:
                    if "MTK_AllInOne_DA" in file or "MTK_DA" in file:
                        loaders.append(os.path.join(root, file))
            loaders = sorted(loaders)[::-1]
            for loader in loaders:
                self.parse_da_loader(loader, self.dasetup)
        else:
            if not os.path.exists(loader):
                self.warning(f"Couldn't open {loader}")
            else:
                self.info(f"Using custom loader: {loader}")
                self.parse_da_loader(loader, self.dasetup)

    def m_extract_emi(self, data):
        idx = data.find(b"\x4D\x4D\x4D\x01\x38\x00\x00\x00")
        if idx != -1:
            data = data[idx:]
            mlen = unpack("<I", data[0x20:0x20 + 4])[0]
            siglen = unpack("<I", data[0x2C:0x2C + 4])[0]
            data = data[:mlen - siglen]
            dramsize = unpack("<I", data[-4:])[0]
            if dramsize == 0:
                data = data[:-0x800]
                dramsize = unpack("<I", data[-4:])[0]
            data = data[-dramsize - 4:-4]
        bldrstring = b"MTK_BLOADER_INFO_v"
        len_bldrstring = len(bldrstring)
        idx = data.find(bldrstring)
        if idx == -1:
            return None
        elif idx == 0 and self.config.chipconfig.damode == DAmodes.XFLASH:
            ver = int(data[idx + len_bldrstring:idx + len_bldrstring + 2].rstrip(b"\x00"))
            return ver, data
        else:
            if data.find(b"MTK_BIN") != -1:
                emi = data[data.find(b"MTK_BIN") + 0xC:]
                ver = int(data[idx + len_bldrstring:idx + len_bldrstring + 2].rstrip(b"\x00"))
                return ver, emi
        return None

    def extract_emi(self, preloader=None) -> bytearray:
        try:
            from core.gold_resolver import resolve_gold_preloader
            gold_pl = resolve_gold_preloader(self.pathconfig)
        except Exception:
            gold_pl = os.path.join(self.pathconfig.get_loader_path(), "Preloader", "preloader_gold.bin")
        if preloader is None and (self.config.hwcode in [0x989, 0x8a00] or getattr(self.config.chipconfig, "dacode", None) == 0x6833):
            preloader = gold_pl

        if preloader is None:
            self.emi = None
            return bytearray()
        if isinstance(preloader, bytearray) or isinstance(preloader, bytes):
            data = bytearray(preloader)
        elif isinstance(preloader, str):
            if os.path.exists(preloader):
                with open(preloader, "rb") as rf:
                    data = rf.read()
            else:
                self.error(f"Preloader : {preloader} doesn't exist.")
                self.emiver = 0
                self.emi = None
                return bytearray()
        try:
            self.emiver, self.emi = self.m_extract_emi(data)
        except Exception:
            self.emiver = 0
            self.emi = None

    def parse_da_loader(self, loader: str, dasetup: dict):
        try:
            with open(loader, 'rb') as bootldr:
                hdr = bootldr.read(0x68)
                count_da = unpack("<I", bootldr.read(4))[0]
                v6 = b"MTK_DA_v6" in hdr
                old_ldr = False
                bootldr.seek(0x6C + 0xD8)
                if bootldr.read(2) == b"\xDA\xDA":
                    offset = 0xD8
                    old_ldr = True
                else:
                    offset = 0xDC
                for i in range(0, count_da):
                    bootldr.seek(0x6C + (i * offset))
                    da = DA(bootldr.read(offset), old_ldr, v6)
                    da.setfilename(loader)
                    if da.hw_code & 0xFF00 == 0x6500 and "mt6590" not in loader:
                        if da.hw_code not in [0x6580]:
                            continue
                    if da.hw_code not in dasetup:
                        if da.hw_code != 0:
                            dasetup[da.hw_code] = [da]
                    else:
                        for ldr in dasetup[da.hw_code]:
                            found = False
                            if da.hw_version == ldr.hw_version:
                                if da.sw_version == ldr.sw_version:
                                    if da.hw_sub_code == da.hw_sub_code:
                                        found = True
                                        break
                        if not found:
                            if da.hw_code != 0:
                                dasetup[da.hw_code].append(da)
                return True
        except Exception as e:
            self.error(f"Couldn't open loader: {loader}. Reason: {str(e)}")
        return False

    def _pick_matching_da(self, loaders):
        for loader in loaders:
            if loader.hw_version <= self.config.hwver or self.config.hwver == 0:
                if loader.sw_version <= self.config.swver or self.config.swver == 0:
                    return loader
        return loaders[0] if loaders else None

    def setup(self):
        dacode = self.config.chipconfig.dacode
        try:
            from core.gold_resolver import resolve_gold_da
            gold_da = resolve_gold_da(self.pathconfig)
        except Exception:
            gold_da = os.path.join(self.pathconfig.get_loader_path(), "MTK_AllInOne_DA_mt6833_gold.bin")

        has_custom_da = bool(self.loader and os.path.exists(self.loader))
        preferred_da = self.loader if has_custom_da else gold_da

        if (self.config.hwcode in [0x989, 0x8a00] or dacode == 0x6833) and preferred_da and os.path.exists(preferred_da):
            is_custom = has_custom_da and (
                not gold_da or os.path.abspath(preferred_da) != os.path.abspath(gold_da)
            )
            label = "Custom DA loader" if is_custom else "device DA loader"
            self.info(f"Target is MT6833/gold: Using {label} {preferred_da}")
            preferred_setup = {}
            self.parse_da_loader(preferred_da, preferred_setup)
            match = None
            for code in (dacode, 0x6833, self.config.hwcode):
                if code and code in preferred_setup:
                    match = self._pick_matching_da(preferred_setup[code])
                    if match is not None:
                        break
            if match is not None:
                self.da_loader = match
                self.loader = preferred_da
                self.mtk.daloader.daconfig.da_loader = self.da_loader
                self.mtk.daloader.daconfig.loader = self.loader
                return self.da_loader

        if dacode in self.dasetup:
            loaders = self.dasetup[dacode]
            gold_loaders = [l for l in loaders if "gold" in l.loader.lower() or "6833" in l.loader.lower()]
            search_loaders = gold_loaders + [l for l in loaders if l not in gold_loaders]
            for loader in search_loaders:
                if loader.hw_version <= self.config.hwver or self.config.hwver == 0:
                    if loader.sw_version <= self.config.swver or self.config.swver == 0:
                        if self.da_loader is None:
                            self.da_loader = loader
                            self.loader = loader.loader
        if self.da_loader is None and dacode != 0x6261:
            self.error("No da_loader config set up")
        self.mtk.daloader.daconfig.da_loader = self.da_loader
        return self.da_loader
