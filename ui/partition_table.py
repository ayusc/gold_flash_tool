import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QLineEdit, QPushButton, QLabel, QHeaderView, QAbstractItemView, QMenu,
    QFileDialog, QMessageBox
)
from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, Signal
from typing import List, Dict
from core.device_info import PartitionInfo
from ui.material3_theme import M3_PALETTE, _checked_icon, _unchecked_icon

class PartitionTableWidget(QWidget):
    read_requested = Signal(list)
    write_requested = Signal(list)
    erase_requested = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.partitions: List[PartitionInfo] = []
        self.loaded_images: Dict[str, str] = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        ctrl_bar = QHBoxLayout()
        ctrl_bar.setSpacing(10)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍  Search partition by name (e.g. boot, vbmeta, super)...")
        self.search_edit.textChanged.connect(self._filter_table)
        ctrl_bar.addWidget(self.search_edit, stretch=2)

        self.btn_sel_all = QPushButton("Select All")
        self.btn_sel_all.clicked.connect(self._select_all)
        ctrl_bar.addWidget(self.btn_sel_all)

        self.btn_sel_none = QPushButton("Clear Selection")
        self.btn_sel_none.clicked.connect(self._select_none)
        ctrl_bar.addWidget(self.btn_sel_none)

        layout.addLayout(ctrl_bar)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "", "#", "Partition Name", "Offset (Sector)", "Size", "Type GUID", "Image File", "Select"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: #181B22;
                alternate-background-color: #1F232C;
                color: #F0F2F6;
                gridline-color: #2D3340;
                selection-background-color: rgba(229, 169, 60, 0.25);
                selection-color: #E5A93C;
            }}
            QTableWidget::item {{
                background-color: #181B22;
                color: #F0F2F6;
                padding: 6px 10px;
                border-bottom: 1px solid rgba(54, 59, 72, 0.4);
            }}
            QTableWidget::item:alternate {{
                background-color: #1F232C;
                color: #F0F2F6;
            }}
            QTableWidget::item:selected {{
                background-color: rgba(229, 169, 60, 0.25);
                color: #E5A93C;
            }}
            QTableWidget::item:disabled {{
                color: #717888;
                background-color: #181B22;
            }}
            QTableWidget::indicator {{
                width: 20px;
                height: 20px;
            }}
            QTableWidget::indicator:checked {{
                image: url("{_checked_icon}");
            }}
            QTableWidget::indicator:unchecked {{
                image: url("{_unchecked_icon}");
            }}
        """)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.Fixed)

        self.table.setColumnWidth(0, 40)
        self.table.setColumnWidth(1, 50)
        self.table.setColumnWidth(2, 170)
        self.table.setColumnWidth(3, 130)
        self.table.setColumnWidth(4, 90)
        self.table.setColumnWidth(5, 140)
        self.table.setColumnWidth(7, 90)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        layout.addWidget(self.table)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(10)

        self.count_label = QLabel("0 Partitions loaded")
        self.count_label.setStyleSheet(f"color: {M3_PALETTE['text_secondary']}; font-size: 12px;")
        action_bar.addWidget(self.count_label)

        action_bar.addStretch()

        self.btn_read = QPushButton("📥  Read Selected")
        self.btn_read.setProperty("class", "PrimaryButton")
        self.btn_read.clicked.connect(self._on_read_clicked)
        action_bar.addWidget(self.btn_read)

        self.btn_write = QPushButton("📤  Flash Selected")
        self.btn_write.clicked.connect(self._on_write_clicked)
        action_bar.addWidget(self.btn_write)

        self.btn_erase = QPushButton("🗑️  Erase")
        self.btn_erase.setProperty("class", "DangerButton")
        self.btn_erase.clicked.connect(self._on_erase_clicked)
        action_bar.addWidget(self.btn_erase)

        layout.addLayout(action_bar)

    def load_partitions(self, partitions: List[PartitionInfo]):
        self.partitions = partitions
        self.table.setRowCount(len(partitions))
        self.count_label.setText(f"{len(partitions)} Partitions loaded (UFS GPT)")

        for row, part in enumerate(partitions):
            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk_item.setCheckState(Qt.Unchecked)
            self.table.setItem(row, 0, chk_item)

            idx_item = QTableWidgetItem(str(part.index))
            idx_item.setTextAlignment(Qt.AlignCenter)
            idx_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 1, idx_item)

            name_item = QTableWidgetItem(part.name)
            name_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 2, name_item)

            offset_hex = f"0x{part.offset_bytes:012x}"
            off_item = QTableWidgetItem(offset_hex)
            off_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 3, off_item)

            size_text = part.human_size
            if part.name.lower() in ["preloader", "preloader_a", "preloader_b"]:
                size_text = "4.00 MB"
            size_item = QTableWidgetItem(size_text)
            size_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 4, size_item)

            guid_str = part.unique_guid or part.type_guid or "-"
            if part.name.lower() in ["preloader", "preloader_a"]:
                guid_str = "UFS_BOOT1_LUN1"
            elif part.name.lower() == "preloader_b":
                guid_str = "UFS_BOOT2_LUN2"
            guid_item = QTableWidgetItem(guid_str)
            guid_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 5, guid_item)

            pname_low = part.name.lower()
            img_path = self.loaded_images.get(pname_low)
            if img_path and os.path.exists(img_path):
                img_item = QTableWidgetItem(img_path)
                img_item.setToolTip(img_path)
                img_item.setForeground(QColor("#4CAF50"))
            else:
                img_item = QTableWidgetItem("-")
                img_item.setForeground(QColor("#717888"))
            img_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 6, img_item)

            btn_select = QPushButton("Select")
            btn_select.setCursor(Qt.PointingHandCursor)
            btn_select.setStyleSheet("""
                QPushButton {
                    background-color: #262B36;
                    color: #E5A93C;
                    border: 1px solid #3E4656;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #323847;
                    border-color: #E5A93C;
                    color: #FFFFFF;
                }
                QPushButton:pressed {
                    background-color: #E5A93C;
                    color: #12151A;
                }
            """)
            btn_select.clicked.connect(lambda _, r=row, p=part: self._on_select_image_for_row(r, p))
            self.table.setCellWidget(row, 7, btn_select)

    def _on_select_image_for_row(self, row: int, part: PartitionInfo):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            f"Select Image for [{part.name}]",
            "",
            "Image Files (*.img *.bin);;All Files (*)"
        )
        if filepath:
            self.set_partition_image(part.name, filepath, row=row)
            chk_item = self.table.item(row, 0)
            if chk_item and (chk_item.flags() & Qt.ItemIsEnabled):
                chk_item.setCheckState(Qt.Checked)

    def set_partition_image(self, part_name: str, filepath: str, row: int = -1):
        if not filepath:
            return
        pname_low = part_name.lower()
        self.loaded_images[pname_low] = filepath

        if row < 0:
            for r in range(self.table.rowCount()):
                item = self.table.item(r, 2)
                if item and item.text().lower() == pname_low:
                    row = r
                    break

        if 0 <= row < self.table.rowCount():
            img_item = QTableWidgetItem(filepath)
            img_item.setToolTip(filepath)
            img_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            img_item.setForeground(QColor("#4CAF50"))
            self.table.setItem(row, 6, img_item)

    def apply_scatter_mapping(self, scatter_dict: Dict[str, str]):
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 2)
            chk_item = self.table.item(row, 0)
            if not name_item or not chk_item:
                continue

            pname = name_item.text().lower()
            pname_base = pname[:-2] if pname.endswith(("_a", "_b")) else pname

            matched_path = scatter_dict.get(pname) or scatter_dict.get(pname_base)
            if matched_path and os.path.exists(matched_path):
                self.set_partition_image(pname, matched_path, row=row)
                chk_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                chk_item.setCheckState(Qt.Checked)
            elif pname in scatter_dict or pname_base in scatter_dict:
                chk_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                chk_item.setCheckState(Qt.Checked)
            elif pname == "frp":
                chk_item.setCheckState(Qt.Unchecked)
                chk_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            else:
                chk_item.setCheckState(Qt.Unchecked)
                chk_item.setFlags(Qt.NoItemFlags)

    def reset_scatter_mapping(self):
        for row in range(self.table.rowCount()):
            chk_item = self.table.item(row, 0)
            if chk_item:
                chk_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                chk_item.setCheckState(Qt.Unchecked)

    def _filter_table(self, query: str):
        query = query.strip().lower()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 2)
            if not name_item:
                continue
            show = query in name_item.text().lower()
            self.table.setRowHidden(row, not show)

    def _select_all(self):
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):
                item = self.table.item(row, 0)
                if item and (item.flags() & Qt.ItemIsEnabled):
                    item.setCheckState(Qt.Checked)

    def _select_none(self):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and (item.flags() & Qt.ItemIsEnabled):
                item.setCheckState(Qt.Unchecked)
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)

    def get_selected_partitions(self) -> List[PartitionInfo]:
        selected = []
        for row in range(self.table.rowCount()):
            chk_item = self.table.item(row, 0)
            if chk_item and chk_item.checkState() == Qt.Checked:
                if row < len(self.partitions):
                    selected.append(self.partitions[row])
        return selected

    def _on_read_clicked(self):
        sel = self.get_selected_partitions()
        if not sel:
            QMessageBox.warning(self, "No Selection", "Please select at least one partition for the operation !")
            return
        self.read_requested.emit(sel)

    def _on_write_clicked(self):
        sel = self.get_selected_partitions()
        if not sel:
            QMessageBox.warning(self, "No Selection", "Please select at least one partition for the operation !")
            return

        for p in sel:
            p_low = p.name.lower()
            if p_low not in self.loaded_images or not os.path.exists(self.loaded_images[p_low]):
                base = p_low[:-2] if p_low.endswith(("_a", "_b")) else p_low
                alt_slot = f"{base}_b" if p_low.endswith("_a") else (f"{base}_a" if p_low.endswith("_b") else None)
                if alt_slot and alt_slot in self.loaded_images and os.path.exists(self.loaded_images[alt_slot]):
                    self.set_partition_image(p.name, self.loaded_images[alt_slot])

        missing = [
            p for p in sel
            if p.name.lower() not in self.loaded_images or not os.path.exists(self.loaded_images[p.name.lower()])
        ]

        handled_bases = set()
        for p in missing:
            p_low = p.name.lower()
            base = p_low[:-2] if p_low.endswith(("_a", "_b")) else p_low
            if base in handled_bases:
                continue
            handled_bases.add(base)

            related = [
                x for x in missing
                if (x.name.lower()[:-2] if x.name.lower().endswith(("_a", "_b")) else x.name.lower()) == base
            ]
            r_names = ", ".join([x.name for x in related])
            prompt_title = f"Select Image for [{r_names}]"

            filepath, _ = QFileDialog.getOpenFileName(
                self,
                prompt_title,
                "",
                "Image Files (*.img *.bin);;All Files (*)"
            )
            if not filepath:
                return

            for x in related:
                self.set_partition_image(x.name, filepath)

        tasks = [
            {"partition": p, "part_name": p.name, "file_path": self.loaded_images[p.name.lower()]}
            for p in sel
        ]
        self.write_requested.emit(tasks)

    def _on_erase_clicked(self):
        sel = self.get_selected_partitions()
        if not sel:
            QMessageBox.warning(self, "No Selection", "Please select at least one partition for the operation !")
            return
        self.erase_requested.emit(sel)

    def _show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return
        row = item.row()
        if row >= len(self.partitions):
            return
        part = self.partitions[row]

        menu = QMenu(self)
        read_act = menu.addAction(f"📥 Read '{part.name}'")
        write_act = menu.addAction(f"📤 Flash image to '{part.name}'...")
        erase_act = menu.addAction(f"🗑️ Erase '{part.name}'")

        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if action == read_act:
            self.read_requested.emit([part])
        elif action == write_act:
            p_low = part.name.lower()
            filepath = self.loaded_images.get(p_low)
            if not filepath or not os.path.exists(filepath):
                filepath, _ = QFileDialog.getOpenFileName(
                    self, f"Select Image for [{part.name}]", "", "Image Files (*.img *.bin);;All Files (*)"
                )
                if filepath:
                    self.set_partition_image(part.name, filepath, row=row)
            if filepath and os.path.exists(filepath):
                self.write_requested.emit([{"partition": part, "part_name": part.name, "file_path": filepath}])
        elif action == erase_act:
            self.erase_requested.emit([part])
