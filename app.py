import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPalette, QColor

from core.paths import get_asset_path
from ui.material3_theme import MATERIAL3_STYLE
from ui.main_window import MainWindow

def main():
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
