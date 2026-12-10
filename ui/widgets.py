from html import escape

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QPlainTextEdit, QCheckBox, QHeaderView, QStyle, QStyleOptionButton, QStyleOptionViewItem
)
from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPixmap, QTextCursor, qGray
from ui.material3_theme import M3_PALETTE
from core.paths import get_asset_path

LOG_COLORS = {
    "success": "#6EE7A0",
    "info": "#8EC5FF",
    "warning": "#FFD078",
    "error": "#FF8F8F",
    "debug": M3_PALETTE["text_tertiary"],
}


def monochrome_icon(name: str) -> QPixmap:
    return monochrome_pixmap(QImage(get_asset_path(name)))


def monochrome_pixmap(source: QImage) -> QPixmap:
    if source.isNull():
        return QPixmap()

    image = source.convertToFormat(QImage.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            pixel = image.pixelColor(x, y)
            gray = qGray(pixel.rgb())
            image.setPixelColor(x, y, QColor(gray, gray, gray, pixel.alpha()))
    return QPixmap.fromImage(image)


class StatusBadge(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.set_idle("IDLE")

    def set_connected(self, text: str = "CONNECTED"):
        self._set_status(f"● {text}", LOG_COLORS["success"], "#14251B", "#2E6041")

    def set_idle(self, text: str = "IDLE"):
        self._set_status(f"○ {text}", "#AAAAAA", "#151515", "#3D3D3D")

    def set_disconnected(self, text: str = "IDLE"):
        self.set_idle(text)

    def set_busy(self, text: str = "WAITING FOR DEVICE..."):
        self._set_status(f"◐ {text}", LOG_COLORS["warning"], "#2C2111", "#634B24")

    def set_error(self, text: str = "CONNECTION FAILED"):
        self._set_status(f"! {text}", LOG_COLORS["error"], "#2D1818", "#693636")

    def _set_status(self, text: str, color: str, background: str, border: str):
        self.setText(text)
        self.setStyleSheet(f"""
            background-color: {background};
            color: {color};
            border: 1px solid {border};
            border-radius: 12px;
            padding: 4px 14px;
            font-weight: 700;
            font-size: 11px;
        """)


class M3Card(QFrame):
    def __init__(self, title: str = "", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("M3CardFrame")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 18, 20, 18)
        self.layout.setSpacing(8)

        if title:
            title_lbl = QLabel(title)
            title_lbl.setProperty("class", "SectionTitle")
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
    def __init__(self, key: str, value: str = "-", parent=None, compact: bool = False):
        super().__init__(parent)
        self.setMinimumHeight(22 if compact else 26)
        layout = QHBoxLayout(self)
        v_pad = 1 if compact else 3
        layout.setContentsMargins(0, v_pad, 0, v_pad)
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

    def __init__(self, icon_name: str, title: str, description: str, button_text: str = "Execute", parent=None):
        super().__init__(parent)
        self.setObjectName("ActionCardFrame")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(16)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(36, 36)
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        self.icon_lbl.setStyleSheet("border: none; background: transparent;")

        pixmap = monochrome_icon(icon_name)
        if not pixmap.isNull():
            self.icon_lbl.setPixmap(pixmap.scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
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
        self.btn.clicked.connect(self.clicked.emit)
        layout.addWidget(self.btn)

class SelectionHeader(QHeaderView):
    selection_requested = Signal(bool)

    def __init__(self, table, select_label: str):
        super().__init__(Qt.Horizontal, table)
        self.select_label = select_label
        self.clear_on_click = False
        self.checkbox = QCheckBox(self.viewport())
        self.checkbox.setObjectName("TableSelectionCheckbox")
        self.checkbox.clicked.connect(self._request_selection)
        self.sectionResized.connect(self._position_checkbox)
        self.geometriesChanged.connect(self._position_checkbox)
        table.horizontalScrollBar().valueChanged.connect(self._position_checkbox)

    def update_selection(self, selected: int, eligible: int, selected_eligible: int):
        self.clear_on_click = selected > 0 and selected_eligible == eligible
        if self.clear_on_click:
            state = Qt.Checked
        elif selected:
            state = Qt.PartiallyChecked
        else:
            state = Qt.Unchecked
        self.checkbox.setCheckState(state)
        self.checkbox.setEnabled(bool(selected or eligible))
        label = "Clear selection" if self.clear_on_click else self.select_label
        self.checkbox.setAccessibleName(label)
        self.checkbox.setToolTip(label)

    def _request_selection(self):
        self.selection_requested.emit(not self.clear_on_click)

    def _position_checkbox(self):
        self.checkbox.adjustSize()
        button = QStyleOptionButton()
        button.initFrom(self.checkbox)
        button.rect = self.checkbox.rect()
        indicator = self.checkbox.style().subElementRect(QStyle.SE_CheckBoxIndicator, button, self.checkbox)

        table = self.parentWidget()
        row = QStyleOptionViewItem()
        row.initFrom(table)
        row.widget = table
        row.features = QStyleOptionViewItem.HasCheckIndicator
        row.rect = QRect(0, 0, self.sectionSize(0), self.height())
        row_indicator = table.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, row, table)

        x = self.sectionViewportPosition(0) + row_indicator.center().x() - indicator.center().x()
        y = self.viewport().rect().center().y() - indicator.center().y()
        self.checkbox.move(x, y)


class LogTerminal(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(3000)

    def append_log(self, level: str, message: str):
        color = LOG_COLORS.get(level.lower(), M3_PALETTE["text_primary"])
        prefix = escape(level.upper())
        body = escape(message).replace("\n", "<br>")
        self.appendHtml(
            f'<span style="color: {color};"><b>[{prefix}]</b> {body}</span>'
        )
        self.moveCursor(QTextCursor.End)
