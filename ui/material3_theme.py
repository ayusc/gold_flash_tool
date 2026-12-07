from core.paths import get_asset_path

_checked_icon = get_asset_path("checkbox_checked.png").replace("\\", "/")
_unchecked_icon = get_asset_path("checkbox_unchecked.png").replace("\\", "/")

M3_PALETTE = {
    "primary": "#E5A93C",
    "on_primary": "#1E1400",
    "primary_hover": "#F5B84B",
    "primary_container": "#33240A",
    "on_primary_container": "#FFDFA0",
    "surface": "#101216",
    "surface_card": "#181B22",
    "surface_high": "#222630",
    "surface_highest": "#2C313E",
    "outline": "#363B48",
    "outline_light": "#454B5C",
    "text_primary": "#F0F2F6",
    "text_secondary": "#A0A7B8",
    "text_tertiary": "#6C7282",
    "success": "#10B981",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "info": "#3B82F6",
}

MATERIAL3_STYLE = f"""
QMainWindow {{
    background-color: {M3_PALETTE["surface"]};
    color: {M3_PALETTE["text_primary"]};
}}

QWidget {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: {M3_PALETTE["text_primary"]};
}}

/* Top App Bar & Header */
QFrame#HeaderFrame {{
    background-color: {M3_PALETTE["surface_card"]};
    border-bottom: 1px solid {M3_PALETTE["outline"]};
    padding: 12px 24px;
}}

/* Cards & Frames */
QFrame.Card {{
    background-color: {M3_PALETTE["surface_card"]};
    border: 1px solid {M3_PALETTE["outline"]};
    border-radius: 12px;
}}

QFrame.Card:hover {{
    border: 1px solid {M3_PALETTE["outline_light"]};
}}

QFrame.ElevatedCard {{
    background-color: {M3_PALETTE["surface_high"]};
    border: 1px solid {M3_PALETTE["outline"]};
    border-radius: 12px;
}}

/* Tab Widget Material 3 Styling */
QTabWidget::pane {{
    border: none;
    background-color: {M3_PALETTE["surface"]};
    padding: 16px 20px;
}}

QTabBar::tab {{
    background: transparent;
    color: {M3_PALETTE["text_secondary"]};
    font-size: 13px;
    font-weight: 600;
    padding: 10px 22px;
    margin-right: 8px;
    border-bottom: 3px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}}

QTabBar::tab:hover {{
    color: {M3_PALETTE["text_primary"]};
    background-color: rgba(229, 169, 60, 0.08);
}}

QTabBar::tab:selected {{
    color: {M3_PALETTE["primary"]};
    border-bottom: 3px solid {M3_PALETTE["primary"]};
    background-color: rgba(229, 169, 60, 0.12);
}}

/* Buttons */
QPushButton {{
    background-color: {M3_PALETTE["surface_high"]};
    color: {M3_PALETTE["text_primary"]};
    border: 1px solid {M3_PALETTE["outline"]};
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: 600;
    font-size: 13px;
}}

QPushButton:hover {{
    background-color: {M3_PALETTE["surface_highest"]};
    border-color: {M3_PALETTE["primary"]};
}}

QPushButton:pressed {{
    background-color: {M3_PALETTE["primary_container"]};
}}

QPushButton:disabled {{
    background-color: rgba(34, 38, 48, 0.5);
    color: {M3_PALETTE["text_tertiary"]};
    border-color: {M3_PALETTE["outline"]};
}}

/* Primary Gold Action Button */
QPushButton.PrimaryButton {{
    background-color: {M3_PALETTE["primary"]};
    color: {M3_PALETTE["on_primary"]};
    border: none;
    border-radius: 8px;
    padding: 10px 24px;
    font-weight: 700;
    font-size: 13px;
}}

QPushButton.PrimaryButton:hover {{
    background-color: {M3_PALETTE["primary_hover"]};
}}

QPushButton.PrimaryButton:pressed {{
    background-color: #D49B30;
}}

QPushButton.PrimaryButton:disabled {{
    background-color: #4A3E26;
    color: #7E7462;
}}

/* Danger Button */
QPushButton.DangerButton {{
    background-color: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.4);
    border-radius: 8px;
    font-weight: 600;
}}

QPushButton.DangerButton:hover {{
    background-color: rgba(239, 68, 68, 0.25);
    border-color: #EF4444;
}}

/* Input Fields */
QLineEdit {{
    background-color: {M3_PALETTE["surface_high"]};
    color: {M3_PALETTE["text_primary"]};
    border: 1px solid {M3_PALETTE["outline"]};
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    selection-background-color: {M3_PALETTE["primary"]};
    selection-color: {M3_PALETTE["on_primary"]};
}}

QLineEdit:focus {{
    border: 2px solid {M3_PALETTE["primary"]};
    background-color: {M3_PALETTE["surface_highest"]};
}}

/* Table Widget */
QTableWidget, QTableView {{
    background-color: #181B22;
    alternate-background-color: #1F232C;
    gridline-color: #2D3340;
    color: #F0F2F6;
    border: 1px solid #363B48;
    border-radius: 10px;
    selection-background-color: rgba(229, 169, 60, 0.25);
    selection-color: #E5A93C;
    font-size: 12px;
}}

QTableWidget::item, QTableView::item {{
    background-color: #181B22;
    color: #F0F2F6;
    padding: 6px 10px;
    border: none;
    border-bottom: 1px solid rgba(54, 59, 72, 0.4);
}}

QTableWidget::item:alternate, QTableView::item:alternate {{
    background-color: #1F232C;
    color: #F0F2F6;
}}

QTableWidget::item:disabled {{
    color: #717888;
    background-color: #181B22;
}}

QTableWidget::item:selected {{
    background-color: rgba(229, 169, 60, 0.25);
    color: #E5A93C;
}}

QHeaderView::section {{
    background-color: {M3_PALETTE["surface_high"]};
    color: {M3_PALETTE["text_secondary"]};
    padding: 8px 10px;
    border: none;
    border-bottom: 2px solid {M3_PALETTE["outline"]};
    border-right: 1px solid {M3_PALETTE["outline"]};
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
}}

/* Console / Log Terminal */
QPlainTextEdit, QTextEdit {{
    background-color: #0A0C0E;
    color: #D1D5DB;
    border: 1px solid {M3_PALETTE["outline"]};
    border-radius: 8px;
    font-family: "JetBrains Mono", "Fira Code", "Courier New", monospace;
    font-size: 12px;
    padding: 10px;
    line-height: 1.4;
}}

/* Progress Bar (High-visibility with percentage text like mtkclient) */
QProgressBar {{
    border: 1px solid #363B48;
    background-color: #14171E;
    border-radius: 8px;
    height: 22px;
    text-align: center;
    color: #F0F2F6;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}

QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #E5A93C, stop:1 #FBD38D);
    border-radius: 7px;
}}

/* ScrollBars */
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {M3_PALETTE["outline"]};
    min-height: 24px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background: {M3_PALETTE["primary"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background: {M3_PALETTE["outline"]};
    min-width: 24px;
    border-radius: 4px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {M3_PALETTE["primary"]};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* Tooltips */
QToolTip {{
    background-color: {M3_PALETTE["surface_highest"]};
    color: {M3_PALETTE["text_primary"]};
    border: 1px solid {M3_PALETTE["outline_light"]};
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* Status Pills */
QLabel.PillConnected {{
    background-color: rgba(16, 185, 129, 0.15);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.4);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 700;
    font-size: 11px;
}}

QLabel.PillDisconnected {{
    background-color: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.4);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 700;
    font-size: 11px;
}}

QLabel.PillBusy {{
    background-color: rgba(245, 158, 11, 0.15);
    color: #FBBF24;
    border: 1px solid rgba(245, 158, 11, 0.4);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 700;
    font-size: 11px;
}}

QLabel.AuthorBadge {{
    background-color: rgba(229, 169, 60, 0.12);
    color: {M3_PALETTE["primary"]};
    border: 1px solid rgba(229, 169, 60, 0.35);
    border-radius: 12px;
    padding: 4px 14px;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.5px;
}}

/* Dialogs & Message Boxes (Material 3 Dark Theme) */
QDialog, QMessageBox {{
    background-color: #181B22;
    color: #F0F2F6;
    border: 1px solid #363B48;
}}

QDialog QLabel, QMessageBox QLabel {{
    color: #F0F2F6;
    background-color: transparent;
    font-size: 13px;
    font-weight: 500;
}}

QDialog QPushButton, QMessageBox QPushButton {{
    background-color: #222630;
    color: #F0F2F6;
    border: 1px solid #363B48;
    border-radius: 6px;
    padding: 6px 18px;
    min-width: 80px;
    font-size: 12px;
    font-weight: 600;
}}

QDialog QPushButton:hover, QMessageBox QPushButton:hover {{
    background-color: #E5A93C;
    color: #1E1400;
    border-color: #E5A93C;
}}

/* Checkbox Indicators */
QTableWidget::indicator, QTableView::indicator, QCheckBox::indicator {{
    width: 20px;
    height: 20px;
}}

QTableWidget::indicator:checked, QTableView::indicator:checked, QCheckBox::indicator:checked {{
    image: url("{_checked_icon}");
}}

QTableWidget::indicator:unchecked, QTableView::indicator:unchecked, QCheckBox::indicator:unchecked {{
    image: url("{_unchecked_icon}");
}}
"""
