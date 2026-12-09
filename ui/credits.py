from PySide6.QtCore import QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QFont, QPainter, QPen, QPixmap, QTransform
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.material3_theme import M3_PALETTE
from ui.widgets import M3Card


CONTRIBUTORS = (
    ("Ayus", "ayusc", "Authentication bypass, DA integration, and bootloader unlock exploit."),
    ("bkerler", "bkerler", "Author of mtkclient, on top of which the tool is built."),
    ("ukriu", "ukriu", "UI development and general improvements."),
    ("R0rt1z2", "R0rt1z2", "For kaeru and liblk."),
)


class ContributorAvatar(QWidget):
    def __init__(self, name: str):
        super().__init__()
        self.initial = name[0].upper()
        self.image = QPixmap()
        self.setFixedSize(54, 54)
        self.setAccessibleName(f"{name}'s GitHub avatar")

    def set_image(self, image: QPixmap):
        self.image = image
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor(M3_PALETTE["outline_light"])))

        if self.image.isNull():
            painter.setBrush(QColor(M3_PALETTE["surface_highest"]))
        else:
            # Cover the square from the center, including when the source is rectangular.
            scale = max(rect.width() / self.image.width(), rect.height() / self.image.height())
            x = rect.center().x() - self.image.width() * scale / 2
            y = rect.center().y() - self.image.height() * scale / 2
            brush = QBrush(self.image)
            brush.setTransform(QTransform.fromTranslate(x, y).scale(scale, scale))
            painter.setBrush(brush)

        painter.drawRoundedRect(rect, 10, 10)
        if self.image.isNull():
            font = painter.font()
            font.setPixelSize(19)
            font.setWeight(QFont.Bold)
            painter.setFont(font)
            painter.setPen(QColor(M3_PALETTE["text_primary"]))
            painter.drawText(rect, Qt.AlignCenter, self.initial)


class CreditsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.network = QNetworkAccessManager(self)
        self.avatars = {}
        self.pending_avatars = set()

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

            avatar = ContributorAvatar(name)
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
        for handle, avatar in self.avatars.items():
            if avatar.image.isNull() and handle not in self.pending_avatars:
                self._request_avatar(handle, retry=True)

    def _request_avatar(self, handle: str, retry: bool):
        self.pending_avatars.add(handle)
        request = QNetworkRequest(QUrl(f"https://github.com/{handle}.png?size=128"))
        request.setTransferTimeout(8000)
        reply = self.network.get(request)
        reply.finished.connect(lambda: self._set_avatar(handle, reply, retry))

    def _set_avatar(self, handle: str, reply: QNetworkReply, retry: bool):
        image = QPixmap()
        if reply.error() == QNetworkReply.NetworkError.NoError:
            image.loadFromData(reply.readAll())
        reply.deleteLater()

        if not image.isNull():
            self.avatars[handle].set_image(image)
        elif retry:
            QTimer.singleShot(1000, self, lambda: self._request_avatar(handle, retry=False))
            return
        self.pending_avatars.discard(handle)
