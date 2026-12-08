import sys
import os

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8", errors="replace")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8", errors="replace")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPalette, QColor

from core.paths import get_asset_path
from ui.material3_theme import MATERIAL3_STYLE
from ui.main_window import MainWindow


def check_deps():
    import logging
    import certifi
    import colorama
    import serial
    import serial.tools.list_ports
    import usb.core
    import usb.util
    import usb.backend.libusb1
    from Crypto.Cipher import AES, PKCS1_OAEP
    from Crypto.Hash import SHA256, CMAC
    from Crypto.PublicKey import RSA
    from Crypto.Util import Counter
    from Crypto.Util.number import long_to_bytes, bytes_to_long
    from core.gold_resolver import resolve_gold_da, resolve_gold_preloader, resolve_gold_lk, resolve_gold_kaeru
    from core.updater import parse_version
    from core.version import APP_VERSION
    from mtkclient.config.mtk_config import MtkConfig
    from mtkclient.Library.mtk_class import Mtk
    from mtkclient.Library.DA.mtk_da_handler import DaHandler

    for asset_path in (resolve_gold_da(), resolve_gold_preloader(), resolve_gold_lk(), resolve_gold_kaeru()):
        if not os.path.exists(asset_path):
            raise FileNotFoundError(f"Missing bundled asset: {asset_path}")
    if not os.path.exists(certifi.where()):
        raise FileNotFoundError(f"Missing CA bundle: {certifi.where()}")
    if not parse_version(APP_VERSION):
        raise ValueError(f"Invalid APP_VERSION: {APP_VERSION}")

    cfg = MtkConfig(loglevel=logging.INFO)
    cfg.init_hwcode(0x989)
    mtk = Mtk(config=cfg, loglevel=logging.INFO)
    DaHandler(mtk, loglevel=logging.INFO)
    mtk.daloader.daconfig.setup()
    if mtk.daloader.daconfig.da_loader is None:
        raise RuntimeError("Failed to initialize MT6833 DA loader")
    mtk.daloader.set_da()
    if mtk.port.cdc.backend is None:
        raise RuntimeError("libusb-1.0 backend failed to initialize")
    _ = (colorama, serial, usb, AES, PKCS1_OAEP, SHA256, CMAC, RSA, Counter, long_to_bytes, bytes_to_long)


def main():
    if "--check-deps" in sys.argv:
        check_deps()
        print("DEPS_OK")
        sys.exit(0)

    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("gold_flash_tool")
    app.setApplicationDisplayName("GOLD FLASH TOOL")
    app.setDesktopFileName("gold_flash_tool")
    app.setOrganizationName("AyusChatterjee")

    dark_pal = QPalette()
    dark_pal.setColor(QPalette.Window, QColor("#181B22"))
    dark_pal.setColor(QPalette.WindowText, QColor("#F0F2F6"))
    dark_pal.setColor(QPalette.Base, QColor("#101216"))
    dark_pal.setColor(QPalette.AlternateBase, QColor("#181B22"))
    dark_pal.setColor(QPalette.ToolTipBase, QColor("#F0F2F6"))
    dark_pal.setColor(QPalette.ToolTipText, QColor("#101216"))
    dark_pal.setColor(QPalette.Text, QColor("#F0F2F6"))
    dark_pal.setColor(QPalette.Button, QColor("#1F232C"))
    dark_pal.setColor(QPalette.ButtonText, QColor("#F0F2F6"))
    dark_pal.setColor(QPalette.BrightText, QColor("#E5A93C"))
    dark_pal.setColor(QPalette.Link, QColor("#E5A93C"))
    dark_pal.setColor(QPalette.Highlight, QColor("#E5A93C"))
    dark_pal.setColor(QPalette.HighlightedText, QColor("#1E1400"))
    app.setPalette(dark_pal)
    app.setStyleSheet(MATERIAL3_STYLE)

    icon_path = get_asset_path("icon.png")
    if os.path.exists(icon_path):
        app_icon = QIcon(icon_path)
        app.setWindowIcon(app_icon)

    window = MainWindow()
    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
