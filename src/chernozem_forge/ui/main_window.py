from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from chernozem_forge.paths import AppPaths
from chernozem_forge.services.i18n import (
    SUPPORTED_LANGUAGES,
    font_family_for_language,
    is_right_to_left,
    set_language as set_global_language,
    t,
    translate_widget_tree,
)
from chernozem_forge.services.profile_store import ProfileStore
from chernozem_forge.services.rename_service import RenameService
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.ui.navigation import Sidebar
from chernozem_forge.ui.pages.about_page import AboutPage
from chernozem_forge.ui.pages.map_conversion import MapConversionPage
from chernozem_forge.ui.pages.batch_rename import BatchRenamePage
from chernozem_forge.ui.pages.settings_page import SettingsPage
from chernozem_forge.ui.pages.texture_naming import TextureNamingPage


class MainWindow(QMainWindow):
    PAGE_ORDER = (
        "texture_naming",
        "map_conversion",
        "assets",
        "settings",
        "about",
    )

    def __init__(self, paths: AppPaths, profiles: ProfileStore, settings: SettingsStore):
        super().__init__()
        self.paths = paths
        self.profiles = profiles
        self.settings = settings
        self.renamer = RenameService(paths.journal)
        self.pages: dict[str, QWidget] = {}
        self.current_page_key = "texture_naming"
        self.setWindowTitle(t("CHERNOZEM FORGE — Asset Naming Toolkit"))
        self.setMinimumSize(1060, 720)
        self.resize(1440, 900)
        self._build_ui()
        self.set_active_profile(self.settings.values.get("active_profile", "CRYENGINE"), persist=False)
        self.set_language(self.settings.values.get("language", "ru"), persist=False)
        self.navigate_to("texture_naming")

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralSurface")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_top_bar())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.sidebar = Sidebar()
        self.sidebar.page_selected.connect(self.navigate_to)
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("WorkspaceStack")

        def add_page(key: str, page: QWidget) -> None:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.pages[key] = page
            self.stack.addWidget(scroll)

        add_page("texture_naming", TextureNamingPage(self.profiles, self.settings, self.renamer, self.set_status))
        add_page("map_conversion", MapConversionPage(self.settings, self.set_status))
        add_page("assets", BatchRenamePage(self.profiles, self.settings, self.renamer, self.set_status))
        add_page(
            "settings",
            SettingsPage(
                self.settings,
                self.paths,
                self.set_status,
                self.set_language,
                profiles=self.profiles,
                active_profile=self.settings.values.get("active_profile", "CRYENGINE"),
                profile_changed=self.set_active_profile,
            ),
        )
        add_page("about", AboutPage(self.set_status))

        # The workspace now uses the full width next to the compact navigation rail.
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)
        root.addWidget(self._build_status_bar())
        self.setCentralWidget(central)

    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(74)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(23, 0, 21, 0)
        layout.setSpacing(10)

        mark = QLabel()
        mark.setObjectName("BrandLogo")
        mark.setFixedSize(38, 38)
        logo_path = Path(__file__).resolve().parents[1] / "resources" / "branding" / "cf_icon.png"
        if logo_path.is_file():
            mark.setPixmap(QPixmap(str(logo_path)).scaled(38, 38, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(mark)

        brand = QLabel("CHERNOZEM")
        brand.setObjectName("Brand")
        forge = QLabel("FORGE")
        forge.setObjectName("BrandAccent")
        brand_layout = QHBoxLayout()
        brand_layout.setContentsMargins(7, 0, 0, 0)
        brand_layout.setSpacing(5)
        brand_layout.addWidget(brand)
        brand_layout.addWidget(forge)
        brand_widget = QWidget()
        brand_widget.setLayout(brand_layout)
        layout.addWidget(brand_widget)

        sep = QLabel("/")
        sep.setObjectName("Muted")
        sep.setContentsMargins(10, 0, 10, 0)
        layout.addWidget(sep)
        descriptor = QLabel(t("ASSET NAMING TOOLKIT"))
        descriptor.setObjectName("Muted")
        descriptor.setStyleSheet("font-size: 7.8pt; font-weight: 650; letter-spacing: 1.35px;")
        layout.addWidget(descriptor)
        layout.addStretch(1)

        profile_label = QLabel(t("PROFILE"))
        profile_label.setObjectName("Muted")
        profile_label.setStyleSheet("font-size: 8pt; letter-spacing: 1px;")
        layout.addWidget(profile_label)
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(178)
        self.profile_combo.setMinimumHeight(37)
        self.profile_combo.addItems([p["name"] for p in self.profiles.list_profiles()])
        self.profile_combo.setProperty("forge_skip_item_translation", True)
        self.profile_combo.currentTextChanged.connect(self._on_profile_combo)
        layout.addWidget(self.profile_combo)

        return bar

    def _build_status_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("StatusBar")
        bar.setFixedHeight(35)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(18, 0, 18, 0)
        self.status_label = QLabel("●  " + t("READY"))
        self.status_label.setObjectName("StatusReady")
        self.status_label.setStyleSheet("font-size: 8pt;")
        layout.addWidget(self.status_label)
        layout.addStretch(1)
        self.profile_status = QLabel(t("PROFILE: ") + "CRYENGINE")
        self.profile_status.setObjectName("Muted")
        self.profile_status.setStyleSheet("font-size: 8pt; letter-spacing: 0.6px;")
        layout.addWidget(self.profile_status)
        return bar

    def set_status(self, message: str) -> None:
        self.status_label.setText("●  " + t(message).upper())

    def _on_profile_combo(self, name: str) -> None:
        if name and name != self.settings.values.get("active_profile"):
            self.set_active_profile(name)

    def set_language(self, language: str, persist: bool = True) -> None:
        language = language if language in SUPPORTED_LANGUAGES else "en"
        previous_language = self.settings.values.get("language", "ru")
        self.settings.values["language"] = language
        if persist:
            try:
                self.settings.save()
            except OSError as exc:
                self.settings.values["language"] = previous_language
                settings_page = self.pages.get("settings")
                if settings_page and hasattr(settings_page, "sync_language"):
                    settings_page.sync_language(previous_language)
                QMessageBox.warning(self, "CHERNOZEM FORGE", str(exc))
                return
        set_global_language(language)
        application = QApplication.instance()
        if application is not None:
            direction = (
                Qt.LayoutDirection.RightToLeft
                if is_right_to_left(language)
                else Qt.LayoutDirection.LeftToRight
            )
            application.setLayoutDirection(direction)
            application.setFont(QFont(font_family_for_language(language), 10))
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
            if is_right_to_left(language)
            else Qt.LayoutDirection.LeftToRight
        )
        translate_widget_tree(self, language)
        self.sidebar.set_language(language)
        for page in self.pages.values():
            if hasattr(page, "retranslate"):
                page.retranslate()
        self.status_label.setText("●  " + t("READY"))
        self.profile_status.setText(t("PROFILE: ") + str(self.settings.values.get("active_profile", "CRYENGINE")).upper())
        self.setWindowTitle(t("CHERNOZEM FORGE — Asset Naming Toolkit"))
        settings_page = self.pages.get("settings")
        if settings_page and hasattr(settings_page, "sync_language"):
            settings_page.sync_language(language)
        self.navigate_to(self.current_page_key)

    def set_active_profile(self, name: str, persist: bool = True) -> None:
        try:
            profile = self.profiles.get(name)
        except Exception:
            profile = self.profiles.get("CRYENGINE")
            name = profile["name"]
        if persist:
            self.settings.values["active_profile"] = name
            self.settings.save()
        if hasattr(self, "profile_combo"):
            self.profile_combo.blockSignals(True)
            self.profile_combo.clear()
            self.profile_combo.addItems([item["name"] for item in self.profiles.list_profiles()])
            self.profile_combo.setCurrentText(name)
            self.profile_combo.blockSignals(False)
        for page in self.pages.values():
            if hasattr(page, "reload_profile"):
                page.reload_profile(profile)
        if hasattr(self, "profile_status"):
            self.profile_status.setText(t("PROFILE: ") + name.upper())

    def navigate_to(self, key: str) -> None:
        if key not in self.PAGE_ORDER:
            return
        previous_key = self.current_page_key
        self.current_page_key = key
        if key == "about" and previous_key != "about":
            about_page = self.pages.get("about")
            if about_page and hasattr(about_page, "on_enter"):
                about_page.on_enter()
        self.stack.setCurrentIndex(self.PAGE_ORDER.index(key))
        self.sidebar.set_active(key)
