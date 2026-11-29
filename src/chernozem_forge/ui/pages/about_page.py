from __future__ import annotations

import random
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QUrl, QRect, QRectF, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import (
    QBrush, QColor, QDesktopServices, QIcon, QLinearGradient, QPainter,
    QPainterPath, QPen, QPixmap,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from chernozem_forge import __version__
from chernozem_forge.services.i18n import t
from chernozem_forge.ui.common import card, eyebrow, subtle, title


RESOURCE_DIR = Path(__file__).resolve().parents[2] / "resources"
ASSET_DIR = RESOURCE_DIR / "branding"
EMAIL_ADDRESS = "narassvetah@gmail.com"




class SupportImageCard(QFrame):
    """Donation card with a dimmed, rounded image background."""

    def __init__(self, image_path: Path, parent=None):
        super().__init__(parent)
        self.setObjectName("AboutSupportCard")
        self._background = QPixmap(str(image_path)) if image_path.is_file() else QPixmap()
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setMinimumHeight(150)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        painter.fillRect(self.rect(), QColor("#292316"))
        bounds = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 9.0, 9.0)
        painter.setClipPath(clip)

        if not self._background.isNull() and self.width() > 0 and self.height() > 0:
            scaled = self._background.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            source = QRect(
                max(0, (scaled.width() - self.width()) // 2),
                max(0, (scaled.height() - self.height()) // 2),
                min(self.width(), scaled.width()),
                min(self.height(), scaled.height()),
            )
            painter.drawPixmap(self.rect(), scaled, source)
        else:
            painter.fillRect(self.rect(), QColor("#292316"))

        # Darken the supplied artwork and add a subtle left-to-right veil so
        # the donation labels, logos and buttons remain readable on top.
        shade = QLinearGradient(0, 0, self.width(), 0)
        shade.setColorAt(0.0, QColor(9, 12, 10, 145))
        shade.setColorAt(0.48, QColor(9, 12, 10, 105))
        shade.setColorAt(1.0, QColor(9, 12, 10, 135))
        painter.fillRect(self.rect(), QBrush(shade))

        painter.setClipping(False)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#806A3E"), 1.0))
        painter.drawRoundedRect(bounds, 9.0, 9.0)
        painter.end()


def _svg_icon(filename: str, size: QSize) -> QIcon:
    path = ASSET_DIR / filename
    if not path.is_file():
        return QIcon()
    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        return QIcon()
    pixmap = QPixmap(size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    natural = renderer.defaultSize()
    scaled = natural.scaled(size, Qt.AspectRatioMode.KeepAspectRatio) if natural.isValid() else size
    renderer.render(
        painter,
        QRectF(
            (size.width() - scaled.width()) / 2,
            (size.height() - scaled.height()) / 2,
            scaled.width(),
            scaled.height(),
        ),
    )
    painter.end()
    return QIcon(pixmap)


class AboutPage(QWidget):
    """Gold-accented product identity, voluntary support and community links."""

    def __init__(self, status_callback=None, parent=None):
        super().__init__(parent)
        self.setObjectName("AboutPage")
        self.status_callback = status_callback
        self._last_biven_line = ""
        self._biven_lines = self._load_biven_lines()
        self._email_animation = None
        self._email_opacity_effect = None
        self._email_reset_timer = QTimer(self)
        self._email_reset_timer.setSingleShot(True)
        self._email_reset_timer.timeout.connect(self._reset_email_button)

        root = QVBoxLayout(self)
        root.setContentsMargins(30, 28, 30, 28)
        root.setSpacing(16)
        page_title = title("About CHERNOZEM FORGE")
        page_title.setObjectName("AboutPageTitle")
        root.addWidget(page_title)

        hero = QFrame()
        hero.setObjectName("AboutHero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_layout.setSpacing(19)

        self.logo_label = QLabel()
        self.logo_label.setObjectName("HeroLogo")
        self.logo_label.setFixedSize(76, 76)
        icon_path = ASSET_DIR / "cf_icon.png"
        if icon_path.is_file():
            self.logo_label.setPixmap(
                QPixmap(str(icon_path)).scaled(
                    76,
                    76,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(self.logo_label, 0, Qt.AlignmentFlag.AlignVCenter)

        identity = QVBoxLayout()
        identity.setSpacing(8)
        name = QLabel("CHERNOZEM FORGE")
        name.setObjectName("HeroBrand")
        identity.addWidget(name)
        self.tagline_label = QLabel()
        self.tagline_label.setObjectName("HeroTagline")
        self.tagline_label.setWordWrap(True)
        identity.addWidget(self.tagline_label)
        self.version_label = QLabel()
        self.version_label.setObjectName("FooterMeta")
        identity.addWidget(self.version_label)
        self.retranslate()
        self.on_enter()
        hero_layout.addLayout(identity, 1)
        root.addWidget(hero)

        support = SupportImageCard(ASSET_DIR / "donations_background.png")
        support_layout = QVBoxLayout(support)
        support_layout.setContentsMargins(18, 16, 18, 16)
        support_layout.setSpacing(11)
        support_layout.addWidget(eyebrow("SUPPORT THE FORGE"))
        support_layout.addWidget(
            subtle("All application functionality is free. Developer support is voluntary.")
        )
        support_layout.addWidget(eyebrow("SUPPORT PLATFORMS"))
        donation_grid = QGridLayout()
        donation_grid.setContentsMargins(0, 3, 0, 0)
        donation_grid.setHorizontalSpacing(10)
        donation_grid.setVerticalSpacing(9)
        donation_items = (
            (
                "Boosty",
                "Boosty_logo.svg",
                "https://boosty.to/narassvetah/donate?forPost=12666627",
                "AboutSupportBoosty",
                QSize(76, 28),
            ),
            (
                "DonationAlerts",
                "DA_Logo_Color.svg",
                "https://www.donationalerts.com/r/narassvetah",
                "AboutSupportDonations",
                QSize(70, 28),
            ),
            (
                "Patreon",
                "PATREON_Lockup_Horizontal_BLACK_RGB.svg",
                "https://www.patreon.com/narassvewtah/posts/donat-for-pack-175367043?utm_medium=clipboard_copy&utm_source=copyLink&utm_campaign=postshare_creator&utm_content=join_link",
                "AboutSupportPatreon",
                QSize(82, 28),
            ),
        )
        for column, item in enumerate(donation_items):
            label, icon_file, url, object_name, icon_size = item
            donation_grid.addWidget(
                self._make_link_button(label, icon_file, url, object_name, icon_size),
                0,
                column,
            )
            donation_grid.setColumnStretch(column, 1)
        support_layout.addLayout(donation_grid)

        root.addWidget(support)

        community, community_layout = card(name="AboutCommunityCard")
        community_layout.addWidget(eyebrow("COMMUNITY / CONTACT"))
        social_grid = QGridLayout()
        social_grid.setContentsMargins(0, 3, 0, 0)
        social_grid.setHorizontalSpacing(9)
        social_grid.setVerticalSpacing(9)
        social_items = (
            ("YouTube", "youtube-168-svgrepo-com.svg", "https://www.youtube.com/@narassvetah", "SocialYouTube", 0, 0),
            ("Telegram", "telegram-svgrepo-com.svg", "https://t.me/narassvetahh", "SocialTelegram", 0, 1),
            ("Discord", "discord-svgrepo-com.svg", "https://discord.gg/4BxTQp67TR", "SocialDiscord", 0, 2),
            ("ArtStation", "artstation-svgrepo-com.svg", "https://www.artstation.com/narassvetah", "SocialArtStation", 1, 0),
        )
        for label, icon_file, url, object_name, row, column in social_items:
            social_grid.addWidget(
                self._make_link_button(label, icon_file, url, object_name, QSize(21, 21)),
                row,
                column,
            )
        for column in range(3):
            social_grid.setColumnStretch(column, 1)
        self.email_button = self._make_email_button()
        # Keep Email directly beneath Telegram in the same grid column.
        social_grid.addWidget(self.email_button, 1, 1)
        community_layout.addLayout(social_grid)
        root.addWidget(community)
        root.addStretch(1)

    @staticmethod
    def _load_biven_lines() -> list[str]:
        path = ASSET_DIR / "Biven.txt"
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return []
        return [line.strip() for line in text.splitlines() if line.strip()]

    def on_enter(self) -> None:
        """Choose a fresh quote whenever the user opens the About page."""
        if not self._biven_lines:
            self.tagline_label.setText("")
            return
        choices = [line for line in self._biven_lines if line != self._last_biven_line]
        selected = random.choice(choices or self._biven_lines)
        self._last_biven_line = selected
        # Biven.txt is user content and deliberately remains untranslated.
        self.tagline_label.setText(selected)

    def _make_email_button(self) -> QPushButton:
        button = QPushButton(t("Email"))
        button.setObjectName("SocialEmail")
        button.setIcon(_svg_icon("email-mail-inbox-svgrepo-com.svg", QSize(21, 21)))
        button.setIconSize(QSize(21, 21))
        button.setMinimumHeight(46)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(f"{t('Copy email address')}: {EMAIL_ADDRESS}")
        button.clicked.connect(self._copy_email)
        button.setStyleSheet(
            "QPushButton#SocialEmail { background: #314332; color: #FFFFFF; "
            "border: 1px solid #526B4F; border-radius: 9px; padding: 8px 13px; "
            "font-weight: 650; }"
            "QPushButton#SocialEmail:hover { background: #526B4F; "
            "border-color: #D7B968; color: #FFFFFF; }"
            "QPushButton#SocialEmail:pressed { background: #263329; }"
        )
        effect = QGraphicsOpacityEffect(button)
        effect.setOpacity(1.0)
        button.setGraphicsEffect(effect)
        self._email_opacity_effect = effect
        return button

    def _copy_email(self) -> None:
        QApplication.clipboard().setText(EMAIL_ADDRESS)
        self.email_button.setText(t("Copied!"))
        self.email_button.setToolTip(f"{t('Copied to clipboard')}: {EMAIL_ADDRESS}")
        self._animate_email_opacity(0.35, 1.0, 340)
        self._email_reset_timer.start(1650)
        if self.status_callback:
            self.status_callback(t("Email address copied to clipboard."))

    def _reset_email_button(self) -> None:
        self.email_button.setText(t("Email"))
        self.email_button.setToolTip(f"{t('Copy email address')}: {EMAIL_ADDRESS}")
        self._animate_email_opacity(0.35, 1.0, 260)

    def _animate_email_opacity(self, start: float, end: float, duration: int) -> None:
        if self._email_animation is not None:
            self._email_animation.stop()
        animation = QPropertyAnimation(self._email_opacity_effect, b"opacity", self)
        animation.setDuration(duration)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._email_animation = animation
        animation.start()

    def _make_link_button(
        self,
        label: str,
        icon_file: str,
        url: str,
        object_name: str,
        icon_size: QSize,
    ) -> QPushButton:
        button = QPushButton(label if object_name.startswith("Social") else "")
        button.setObjectName(object_name)
        button.setIcon(_svg_icon(icon_file, QSize(110, 34) if object_name.startswith("AboutSupport") else QSize(24, 24)))
        button.setIconSize(icon_size)
        button.setMinimumHeight(46)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(label)
        button.clicked.connect(
            lambda _checked=False, target=url: QDesktopServices.openUrl(QUrl(target))
        )
        brand_colors = {
            "AboutSupportBoosty": ("#3C281F", "#765039"),
            "AboutSupportDonations": ("#202A43", "#40577F"),
            "AboutSupportPatreon": ("#312326", "#654148"),
            "SocialYouTube": ("#B92323", "#E14444"),
            "SocialTelegram": ("#187DB8", "#299BD9"),
            "SocialArtStation": ("#244B78", "#35699F"),
            "SocialDiscord": ("#5865F2", "#737DF8"),
            "SocialEmail": ("#314332", "#526B4F"),
        }
        if object_name in brand_colors:
            base, hover = brand_colors[object_name]
            button.setStyleSheet(
                f"QPushButton#{object_name} {{ background: {base}; color: #FFFFFF; "
                f"border: 1px solid {hover}; border-radius: 9px; padding: 8px 13px; }}"
                f"QPushButton#{object_name}:hover {{ background: {hover}; "
                "border-color: #D7B968; }}"
                f"QPushButton#{object_name}:pressed {{ background: {base}; }}"
            )
        return button

    def retranslate(self) -> None:
        # The Biven line is user content and remains verbatim in every UI locale.
        self.version_label.setText(f"{t('VERSION').upper()}  /  {__version__}")
