from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.widgets import M3Card


CONTRIBUTORS = (
    ("Ayus", "ayusc", "Authentication bypass, DA integration, and bootloader unlock exploit."),
    ("bkerler", "bkerler", "Author of mtkclient, on top of which the tool is built."),
    ("ukriu", "ukriu", "UI development and general improvements."),
    ("R0rt1z2", "R0rt1z2", "For kaeru and liblk."),
)


class CreditsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.network = QNetworkAccessManager(self)
        self.avatars = {}
        self.avatars_requested = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        heading = QLabel("Credits")
        heading.setProperty("class", "PageTitle")
        layout.addWidget(heading)

        for name, handle, contribution in CONTRIBUTORS:
            card = M3Card()
            row = QHBoxLayout()
            row.setSpacing(14)

            avatar = QLabel(name[0].upper())
            avatar.setObjectName("ContributorAvatar")
            avatar.setAlignment(Qt.AlignCenter)
            avatar.setFixedSize(54, 54)
            avatar.setAccessibleName(f"{name}'s GitHub avatar")
            self.avatars[handle] = avatar
            row.addWidget(avatar)

            details = QVBoxLayout()
            details.setSpacing(4)
            title = QLabel(name)
            title.setProperty("class", "SectionTitle")
            details.addWidget(title)
            description = QLabel(contribution)
            description.setProperty("class", "Muted")
            description.setWordWrap(True)
            details.addWidget(description)
            row.addLayout(details, stretch=1)

            profile = QPushButton(f"@{handle}")
            profile.setAccessibleName(f"Open {name}'s GitHub profile")
            profile.clicked.connect(
                lambda checked=False, user=handle: QDesktopServices.openUrl(
                    QUrl(f"https://github.com/{user}")
                )
            )
            row.addWidget(profile)
            card.add_layout(row)
            layout.addWidget(card)

        layout.addStretch()

    def showEvent(self, event):
        super().showEvent(event)
        if self.avatars_requested:
            return
        self.avatars_requested = True
        for handle, avatar in self.avatars.items():
            request = QNetworkRequest(QUrl(f"https://github.com/{handle}.png?size=128"))
            request.setTransferTimeout(8000)
            reply = self.network.get(request)
            reply.finished.connect(lambda response=reply, label=avatar: self._set_avatar(response, label))

    def _set_avatar(self, reply: QNetworkReply, label: QLabel):
        if reply.error() == QNetworkReply.NetworkError.NoError:
            pixmap = QPixmap()
            if pixmap.loadFromData(reply.readAll()):
                label.setPixmap(pixmap.scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        reply.deleteLater()
