import os
import sys
import logging
from mtkclient.Library.gui_utils import LogBase, logsetup
from mtkclient.config.payloads import PathConfig
from mtkclient.Library.error import ErrorHandler


class DaHandler(metaclass=LogBase):
    def __init__(self, mtk, loglevel=logging.INFO):
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(
            self, self.__logger, loglevel, mtk.config.gui
        )
        self.info = self.__logger.info
        self.debug = self.__logger.debug
        self.error = self.__logger.error
        self.warning = self.__logger.warning
        self.config = mtk.config
        self.loader = mtk.config.loader
        self.vid = mtk.config.vid
        self.pid = mtk.config.pid
        self.interface = mtk.config.interface
        self.pathconfig = PathConfig()
        self.eh = ErrorHandler()
        self.mtk = mtk

    @staticmethod
    def close():
        sys.exit(0)

    def reboot(self, mtk=None, bootmode=None) -> bool:
        m = mtk if mtk is not None else self.mtk
        if m is None or getattr(m, "daloader", None) is None:
            return False
        state_file = os.path.join(m.config.hwparam_path, ".state")
        if os.path.exists(state_file):
            try:
                os.remove(state_file)
            except Exception:
                pass
        if bootmode is None:
            bootmode = m.daloader.ShutDownModes.HOME_SCREEN
        return bool(m.daloader.shutdown(bootmode=bootmode))

    def configure_da(self, mtk):
        if mtk.reinited:
            return mtk
        if mtk is None:
            return None

        from core.gold_resolver import resolve_gold_da, resolve_gold_preloader

        gold_da = resolve_gold_da(mtk.pathconfig)
        gold_pl = resolve_gold_preloader(mtk.pathconfig)
        mtk.config.loader = gold_da
        mtk.config.preloader_filename = gold_pl
        if os.path.exists(gold_pl):
            with open(gold_pl, "rb") as rf:
                mtk.config.preloader = rf.read()

        self.info("Dimensity 6080 / MT6833 detected in Preloader mode.")
        self.info(f"Using device DA: {gold_da}")
        self.info(f"Using device Preloader: {gold_pl}")
        mtk.daloader.daconfig.loader = gold_da
        mtk.daloader.daconfig.extract_emi(gold_pl)
        mtk.daloader.patch = False

        if not mtk.daloader.upload_da(preloader=mtk.config.preloader):
            self.error("Failed to upload da.")
            return None
        mtk.daloader.writestate()
        return mtk
