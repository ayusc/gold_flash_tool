from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar, QApplication
)
from PySide6.QtCore import Qt, QThread, Signal

from core.updater import UpdateInfo, fetch_latest_release, download_update_file
from ui.material3_theme import M3_PALETTE


class UpdateCheckThread(QThread):
    result_signal = Signal(object, str)

    def run(self):
        try:
            info = fetch_latest_release()
            self.result_signal.emit(info, "")
        except Exception as e:
            self.result_signal.emit(None, str(e))


class UpdateDownloadThread(QThread):
    progress_signal = Signal(object, object)
    finished_signal = Signal(bool, str)

    def __init__(self, info: UpdateInfo, staging_path: str):
        super().__init__()
        self.info = info
        self.staging_path = staging_path
        self._cancelled = False

    def request_cancel(self):
        self._cancelled = True

    def run(self):
        try:
            download_update_file(
                download_url=self.info.download_url,
                staging_path=self.staging_path,
                expected_size=self.info.asset_size,
                progress_callback=lambda cur, tot: self.progress_signal.emit(cur, tot),
                cancel_check=lambda: self._cancelled,
            )
            self.finished_signal.emit(True, "")
        except InterruptedError as e:
            self.finished_signal.emit(False, str(e))
        except Exception as e:
            self.finished_signal.emit(False, str(e))


class UpdateAvailableDialog(QDialog):
    def __init__(self, info: UpdateInfo, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Update Available")
        self.setModal(True)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        heading = QLabel("New update is Available !")
        heading.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {M3_PALETTE['primary']};")
        layout.addWidget(heading)

        size_mb = f" ({info.asset_size / (1024 * 1024):.1f} MB)" if info.asset_size > 0 else ""
        details = QLabel(
            f"Current version: {info.current_version}\n"
            f"Latest version: {info.latest_version}\n"
            f"Package: {info.asset_name}{size_mb}"
        )
        details.setStyleSheet(f"font-size: 13px; color: {M3_PALETTE['text_primary']};")
        details.setWordWrap(True)
        layout.addWidget(details)

        if info.release_notes:
            notes = QLabel(info.release_notes[:400])
            notes.setWordWrap(True)
            notes.setStyleSheet(
                f"font-size: 12px; color: {M3_PALETTE['text_secondary']}; "
                f"background-color: {M3_PALETTE['surface']}; border: 1px solid {M3_PALETTE['outline']}; "
                "border-radius: 6px; padding: 8px;"
            )
            layout.addWidget(notes)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        btn_later = QPushButton("Later")
        btn_later.clicked.connect(self.reject)
        btn_row.addWidget(btn_later)

        btn_download = QPushButton("Download Now")
        btn_download.setProperty("class", "PrimaryButton")
        btn_download.setDefault(True)
        btn_download.clicked.connect(self.accept)
        btn_row.addWidget(btn_download)

        layout.addLayout(btn_row)


class UpdateDownloadDialog(QDialog):
    def __init__(self, info: UpdateInfo, staging_path: str, parent=None):
        super().__init__(parent)
        self.info = info
        self.staging_path = staging_path
        self.completed = False
        self.was_cancelled = False
        self.error_message = ""

        self.setWindowTitle("Downloading Update")
        self.setModal(True)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        heading = QLabel(f"Downloading {info.asset_name} ({info.latest_version})...")
        heading.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {M3_PALETTE['text_primary']};")
        heading.setWordWrap(True)
        layout.addWidget(heading)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setFixedHeight(22)
        layout.addWidget(self.progress_bar)

        self.detail_label = QLabel("Connecting to GitHub...")
        self.detail_label.setStyleSheet(f"font-size: 12px; color: {M3_PALETTE['text_secondary']};")
        layout.addWidget(self.detail_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self._cancel_download)
        btn_row.addWidget(self.btn_cancel)
        layout.addLayout(btn_row)

        self.thread = UpdateDownloadThread(info, staging_path)
        self.thread.progress_signal.connect(self._on_progress)
        self.thread.finished_signal.connect(self._on_finished)
        self.thread.start()

    def _on_progress(self, cur: int, tot: int):
        if tot and tot > 0:
            pct = min(100, max(0, int((cur * 100) / tot)))
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(pct)
            self.detail_label.setText(
                f"{cur / (1024 * 1024):.1f} MB / {tot / (1024 * 1024):.1f} MB ({pct}%)"
            )
        else:
            self.progress_bar.setRange(0, 0)
            self.detail_label.setText(f"{cur / (1024 * 1024):.1f} MB downloaded...")

    def _cancel_download(self):
        self.was_cancelled = True
        self.btn_cancel.setEnabled(False)
        self.detail_label.setText("Cancelling download...")
        self.thread.request_cancel()

    def _on_finished(self, ok: bool, err: str):
        if ok:
            self.completed = True
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            self.detail_label.setText("Download complete! Launching update...")
            QApplication.processEvents()
            self.accept()
        else:
            self.error_message = err
            self.reject()

    def closeEvent(self, event):
        if self.thread.isRunning():
            self._cancel_download()
            self.thread.wait(3000)
        super().closeEvent(event)
