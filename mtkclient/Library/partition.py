import logging

from mtkclient.Library.gui_utils import LogBase, logsetup
from mtkclient.Library.Partitions.gpt import gpt, GptSettings
from mtkclient.Library.realtime import MTKFileHandler


class Partition(metaclass=LogBase):
    def __init__(self, mtk, readflash, read_pmt, loglevel=logging.INFO):
        self.mtk = mtk
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(self, self.__logger,
                                                                                  loglevel, mtk.config.gui)
        self.config = self.mtk.config
        self.readflash = readflash
        self.read_pmt = read_pmt
        if self.config.gpt_file is not None:
            self.gptfilename = self.config.gpt_file
            self.readflash = self.readflash_override

    def readflash_override(self, addr: int, length: int, filename: str = "", parttype: str = "",
                           display: bool = False) -> bytes:
        with open(self.gptfilename, "rb") as rf:
            rf.seek(addr)
            data = rf.read(length)
            if filename == "":
                return data
        return b""

    def parse_gpt(self, fh, gpt_settings=None):
        if gpt_settings is None:
            gpt_settings = getattr(self.config, "gpt_settings", None)
        if gpt_settings is None:
            from mtkclient.Library.Partitions.gpt import GptSettings
            gpt_settings = GptSettings(0, 0, 0)
        guid_gpt = gpt(rf=fh, filesize=self.mtk.daloader.daconfig.storage.flashsize,
                       num_part_entries=gpt_settings.gpt_num_part_entries,
                       part_entry_size=gpt_settings.gpt_part_entry_size,
                       part_entry_start_lba=gpt_settings.gpt_part_entry_start_lba,
                       )
        guid_gpt.sectorsize = self.config.pagesize
        fh.seek(0)
        header = guid_gpt.parseheader()
        if header.signature == b'\x00\x00\x00\x00\x00\x00\x00\x00':
            fh.seek(self.mtk.daloader.daconfig.storage.flashsize - 0x4000)
            guid_gpt = gpt(rf=fh, filesize=self.mtk.daloader.daconfig.storage.flashsize,
                           num_part_entries=gpt_settings.gpt_num_part_entries,
                           part_entry_size=gpt_settings.gpt_part_entry_size,
                           part_entry_start_lba=gpt_settings.gpt_part_entry_start_lba,
                           )
            guid_gpt.sectorsize = self.config.pagesize
            header = guid_gpt.parseheader()
            if header.signature == b'\x00\x00\x00\x00\x00\x00\x00\x00':
                return None, None
        sectors = header.first_usable_lba
        if sectors == 0:
            return None, None
        fh.seek(0)
        guid_gpt = gpt(rf=fh, filesize=self.mtk.daloader.daconfig.storage.flashsize,
                       num_part_entries=gpt_settings.gpt_num_part_entries,
                       part_entry_size=gpt_settings.gpt_part_entry_size,
                       part_entry_start_lba=gpt_settings.gpt_part_entry_start_lba,
                       )
        guid_gpt.sectorsize = self.config.pagesize
        guid_gpt.parse()
        return guid_gpt

    def get_gpt(self, gpt_settings=None, parttype: str = "user") -> tuple:
        if gpt_settings is None:
            gpt_settings = getattr(self.config, "gpt_settings", None)
        if gpt_settings is None:
            gpt_settings = GptSettings(0, 0, 0)
        fh = MTKFileHandler(mtk=self.mtk, parttype=parttype)
        fh.pagesize = self.config.pagesize
        fh.filesize = self.mtk.daloader.daconfig.storage.flashsize
        fh.seek(0)
        data = fh.read(2 * self.config.pagesize)
        if not data:
            return None, None
        if data[self.config.pagesize:self.config.pagesize + 8] == b"EFI PART" or data[0x1FE:0x200] == b"\x55\xAA":
            fh.seek(0)
            partentries = self.parse_gpt(fh, gpt_settings)
            if partentries is None or isinstance(partentries, tuple):
                return None, None
            fh.seek(0)
            data = fh.read(33 * self.config.pagesize)
            return data, partentries
        return data, None

    def get_backup_gpt(self, lun, gpt_num_part_entries, gpt_part_entry_size, gpt_part_entry_start_lba,
                       parttype="user") -> bytes:
        fh = MTKFileHandler(mtk=self.mtk, parttype=parttype)
        fh.seek(0)
        fh.pagesize = self.config.pagesize
        fh.filesize = self.mtk.daloader.daconfig.storage.flashsize
        guid_gpt = gpt(rf=fh, filesize=self.mtk.daloader.daconfig.storage.flashsize,
                       num_part_entries=gpt_num_part_entries,
                       part_entry_size=gpt_part_entry_size,
                       part_entry_start_lba=gpt_part_entry_start_lba,
                       )
        header = guid_gpt.parseheader()
        sectors = header.first_usable_lba - 1
        fh.seek(header.backup_lba * self.config.pagesize)
        fh.filesize = (header.backup_lba * self.config.pagesize) + sectors * self.config.pagesize
        data = fh.read(sectors * self.config.pagesize)
        return data
