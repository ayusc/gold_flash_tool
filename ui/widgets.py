import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QPlainTextEdit, QProgressBar, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor, QPixmap
from ui.material3_theme import M3_PALETTE
from core.paths import get_asset_path

class StatusBadge(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.set_idle("IDLE")

    def set_connected(self, text: str = "CONNECTED"):
        self.setText(f"● {text}")
        self.setStyleSheet("""
            background-color: rgba(16, 185, 129, 0.15);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.4);
            border-radius: 12px;
            padding: 4px 14px;
            font-weight: 700;
            font-size: 11px;
        """)

    def set_idle(self, text: str = "IDLE"):
        self.setText(f"○ {text}")
        self.setStyleSheet("""
            background-color: rgba(156, 163, 175, 0.15);
            color: #9CA3AF;
            border: 1px solid rgba(156, 163, 175, 0.4);
            border-radius: 12px;
            padding: 4px 14px;
            font-weight: 700;
            font-size: 11px;
        """)

    def set_disconnected(self, text: str = "IDLE"):
        self.set_idle(text)

    def set_busy(self, text: str = "WAITING FOR DEVICE..."):
        self.setText(f"◐ {text}")
        self.setStyleSheet("""
            background-color: rgba(245, 158, 11, 0.15);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.4);
            border-radius: 12px;
            padding: 4px 14px;
            font-weight: 700;
            font-size: 11px;
        """)

class M3Card(QFrame):
    def __init__(self, title: str = "", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("M3CardFrame")
        self.setStyleSheet(f"""
            #M3CardFrame {{
                background-color: {M3_PALETTE["surface_card"]};
                border: 1px solid {M3_PALETTE["outline"]};
                border-radius: 10px;
            }}
            QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 16, 18, 18)
        self.layout.setSpacing(10)

        if title:
            title_lbl = QLabel(title)
            title_lbl.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {M3_PALETTE['text_primary']}; padding-bottom: 2px;")
            title_lbl.setMinimumHeight(28)
            self.layout.addWidget(title_lbl)

            if subtitle:
                sub_lbl = QLabel(subtitle)
                sub_lbl.setStyleSheet(f"font-size: 12px; color: {M3_PALETTE['text_secondary']}; padding-bottom: 2px; margin-bottom: 6px;")
                self.layout.addWidget(sub_lbl)

    def add_widget(self, widget: QWidget):
        self.layout.addWidget(widget)

    def add_layout(self, layout):
        self.layout.addLayout(layout)

class InfoRow(QWidget):
    def __init__(self, key: str, value: str = "-", parent=None):
        super().__init__(parent)
        self.setMinimumHeight(26)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 3, 0, 3)
        layout.setSpacing(10)

        self.key_lbl = QLabel(key)
        self.key_lbl.setStyleSheet(f"color: {M3_PALETTE['text_secondary']}; font-size: 12px; font-weight: 500; border: none; background: transparent;")

        self.val_lbl = QLabel(value)
        self.val_lbl.setStyleSheet(f"color: {M3_PALETTE['text_primary']}; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.val_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)

        layout.addWidget(self.key_lbl)
        layout.addStretch()
        layout.addWidget(self.val_lbl)

    def set_value(self, val: str):
        self.val_lbl.setText(val)

class ActionCard(QFrame):
    clicked = Signal()

    def __init__(self, icon_name: str, title: str, description: str, button_text: str = "Execute", is_danger: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("ActionCardFrame")
        self.setStyleSheet(f"""
            QFrame#ActionCardFrame {{
                background-color: {M3_PALETTE["surface_card"]};
                border: 1px solid {M3_PALETTE["outline"]};
                border-radius: 10px;
            }}
            QFrame#ActionCardFrame:hover {{
                border: 1px solid {M3_PALETTE["primary"]};
                background-color: {M3_PALETTE["surface_high"]};
            }}
            QLabel {{
                border: none !important;
                background: transparent !important;
                padding: 0px !important;
                margin: 0px !important;
            }}
            QWidget {{
                border: none !important;
                background: transparent !important;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(16)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(36, 36)
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        self.icon_lbl.setStyleSheet("border: none; background: transparent;")

        icon_resolved = get_asset_path(icon_name)
        if os.path.exists(icon_resolved):
            pix = QPixmap(icon_resolved).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.icon_lbl.setPixmap(pix)
        else:
            self.icon_lbl.setText("⚡")
            self.icon_lbl.setStyleSheet("font-size: 22px; border: none; background: transparent;")
        layout.addWidget(self.icon_lbl)

        vbox = QVBoxLayout()
        vbox.setSpacing(4)
        vbox.setContentsMargins(0, 0, 0, 0)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {M3_PALETTE['text_primary']}; border: none; background: transparent;")
        vbox.addWidget(title_lbl)

        desc_lbl = QLabel(description)
        desc_lbl.setStyleSheet(f"font-size: 12px; color: {M3_PALETTE['text_secondary']}; border: none; background: transparent;")
        desc_lbl.setWordWrap(True)
        vbox.addWidget(desc_lbl)

        layout.addLayout(vbox, stretch=1)

        self.btn = QPushButton(button_text)
        self.btn.setMinimumWidth(150)
        self.btn.setFixedHeight(38)
        if is_danger:
            self.btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(239, 68, 68, 0.15);
                    color: #EF4444;
                    border: 1.5px solid #EF4444;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: 700;
                    padding: 6px 16px;
                }
                QPushButton:hover {
                    background-color: #EF4444;
                    color: #FFFFFF;
                }
                QPushButton:pressed {
                    background-color: #DC2626;
                }
                QPushButton:disabled {
                    background-color: #1F1919;
                    color: #8C5555;
                    border: 1.5px solid #4D2828;
                }
            """)
        else:
            self.btn.setStyleSheet("""
                QPushButton {
                    background-color: #E5A93C;
                    color: #12151B;
                    border: 1.5px solid #F5B84B;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: 700;
                    padding: 6px 16px;
                }
                QPushButton:hover {
                    background-color: #F5B84B;
                    border-color: #FFDFA0;
                }
                QPushButton:pressed {
                    background-color: #D49B30;
                }
                QPushButton:disabled {
                    background-color: #1E232D;
                    color: #8A96A8;
                    border: 1.5px solid #3F4756;
                }
            """)
        self.btn.clicked.connect(self.clicked.emit)
        layout.addWidget(self.btn)

class LogTerminal(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(3000)

    def append_log(self, level: str, message: str):
        color_map = {
            "success": "#34D399",
            "info": "#60A5FA",
            "warning": "#FBBF24",
            "error": "#F87171",
            "debug": "#9CA3AF"
        }
        color = color_map.get(level.lower(), "#E5E7EB")
        prefix = level.upper()

        html_msg = f'<span style="color: {M3_PALETTE["text_tertiary"]};">[{prefix}]</span> <span style="color: {color};">{message}</span>'
        self.appendHtml(html_msg)
        self.moveCursor(QTextCursor.End)
