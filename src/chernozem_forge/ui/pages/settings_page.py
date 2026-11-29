from __future__ import annotations

import os
import subprocess
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from chernozem_forge.paths import AppPaths
from chernozem_forge.services.i18n import populate_language_combo, t
from chernozem_forge.services.profile_store import ProfileStore
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.styles.theme import DARK_THEME, GRAPHITE_THEME
from chernozem_forge.ui.common import action_button, card, eyebrow, subtle, title
from chernozem_forge.ui.pages.presets import PresetsPage


class SettingsPage(QWidget):
    """Application preferences with profile management as an inner settings tab."""

    def __init__(
        self,
        settings: SettingsStore,
        paths: AppPaths,
        status_callback,
        language_callback=None,
        profiles: ProfileStore | None = None,
        active_profile: str = "CRYENGINE",
        profile_changed=None,
        parent=None,
    ):
        super().__init__(parent)
        self.settings = settings
        self.paths = paths
        self.status_callback = status_callback
        self.language_callback = language_callback
        self.profiles = profiles
        self.profile_changed = profile_changed
        self._build_ui(active_profile)
        self.load_values()

    def _build_ui(self, active_profile: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(12)
        root.addWidget(title("Settings"))
        root.addWidget(subtle("Configure application preferences and manage naming profiles."))

        self.tabs = QTabWidget()
        self.tabs.setObjectName("SettingsTabs")
        root.addWidget(self.tabs, 1)

        general_page = QWidget()
        general_layout = QGridLayout(general_page)
        general_layout.setContentsMargins(16, 16, 16, 14)
        general_layout.setHorizontalSpacing(14)
        general_layout.setVerticalSpacing(14)
        general_layout.setColumnStretch(0, 1)
        general_layout.setColumnStretch(1, 1)

        # Appearance: consistent form rows keep labels and controls aligned.
        appearance_card, al = card()
        al.addWidget(eyebrow("APPEARANCE"))
        appearance_form = QFormLayout()
        appearance_form.setContentsMargins(0, 2, 0, 2)
        appearance_form.setHorizontalSpacing(16)
        appearance_form.setVerticalSpacing(10)
        appearance_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Dark Industrial", "Dark Industrial")
        self.theme_combo.addItem("High Contrast Graphite", "High Contrast Graphite")
        appearance_form.addRow(QLabel(t("Interface theme")), self.theme_combo)
        self.language_combo = QComboBox()
        self.language_combo.setMinimumWidth(0)
        populate_language_combo(self.language_combo, self.settings.values.get("language", "ru"))
        appearance_form.addRow(QLabel(t("Language")), self.language_combo)
        al.addLayout(appearance_form)
        al.addWidget(subtle("The default Dark Industrial palette follows the CHERNOZEM FORGE product brief."))
        general_layout.addWidget(appearance_card, 0, 0, Qt.AlignmentFlag.AlignTop)

        naming_card, nl = card()
        nl.addWidget(eyebrow("NAME NORMALIZATION"))
        self.spaces = QCheckBox(t("Convert spaces to underscores"))
        self.invalid = QCheckBox(t("Remove Windows-invalid filename characters"))
        self.collapse = QCheckBox(t("Collapse repeated separators"))
        self.lowercase = QCheckBox(t("Convert generated names to lowercase"))
        naming_grid = QGridLayout()
        naming_grid.setContentsMargins(0, 2, 0, 0)
        naming_grid.setHorizontalSpacing(12)
        naming_grid.setVerticalSpacing(12)
        naming_grid.addWidget(self.spaces, 0, 0)
        naming_grid.addWidget(self.invalid, 1, 0)
        naming_grid.addWidget(self.collapse, 0, 1)
        naming_grid.addWidget(self.lowercase, 1, 1)
        nl.addLayout(naming_grid)
        general_layout.addWidget(naming_card, 0, 1, Qt.AlignmentFlag.AlignTop)

        operations_card, ol = card()
        ol.addWidget(eyebrow("FILE OPERATIONS"))
        self.confirm = QCheckBox(t("Ask for confirmation before applying a rename"))
        self.recursive = QCheckBox(t("Include subfolders by default when adding a folder"))
        self.logging = QCheckBox(t("Keep full rename history (the last operation is always retained for undo)"))
        for check in (self.confirm, self.recursive, self.logging):
            ol.addWidget(check)
        general_layout.addWidget(operations_card, 1, 0, Qt.AlignmentFlag.AlignTop)

        local_card, ll = card()
        ll.addWidget(eyebrow("LOCAL DATA"))
        self.path_label = QLabel(str(self.paths.root))
        self.path_label.setObjectName("Mono")
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        ll.addWidget(self.path_label)
        row = QHBoxLayout()
        self.open_folder = action_button("Open data folder")
        self.open_folder.clicked.connect(self.open_data_folder)
        row.addWidget(self.open_folder)
        row.addStretch(1)
        ll.addLayout(row)
        general_layout.addWidget(local_card, 1, 1, Qt.AlignmentFlag.AlignTop)

        save_row = QHBoxLayout()
        save_row.setContentsMargins(0, 2, 0, 0)
        save_row.addStretch(1)
        self.save_button = action_button("Save settings", primary=True)
        self.save_button.setMinimumWidth(150)
        self.save_button.clicked.connect(self.save_values)
        save_row.addWidget(self.save_button)
        general_layout.addLayout(save_row, 2, 0, 1, 2)
        general_layout.setRowStretch(3, 1)
        self.tabs.addTab(general_page, t("General settings"))

        self.profiles_page: PresetsPage | None = None
        if self.profiles is not None:
            self.profiles_page = PresetsPage(
                self.profiles,
                active_profile,
                self._profile_changed,
                self.status_callback,
            )
            self.tabs.addTab(self.profiles_page, t("Naming Presets"))

    def _profile_changed(self, name: str) -> None:
        if self.profile_changed:
            self.profile_changed(name)

    def refresh_profiles(self, active_name: str | None = None) -> None:
        if self.profiles_page is not None:
            names = {profile["name"] for profile in self.profiles.list_profiles()}
            wanted = active_name or self.profiles_page.current_profile
            if wanted != self.profiles_page.current_profile or wanted not in names:
                self.profiles_page.refresh_profiles(wanted)

    def reload_profile(self, profile: dict) -> None:
        """Keep the embedded profile editor synchronized with the top-bar profile selector."""
        if self.profiles_page is not None:
            name = str(profile.get("name", ""))
            if name and name != self.profiles_page.current_profile:
                self.profiles_page.refresh_profiles(name)

    def load_values(self) -> None:
        values = self.settings.values
        theme_index = self.theme_combo.findData(values.get("theme", "Dark Industrial"))
        self.theme_combo.setCurrentIndex(max(0, theme_index))
        language_index = self.language_combo.findData(values.get("language", "ru"))
        self.language_combo.setCurrentIndex(max(0, language_index))
        self.spaces.setChecked(bool(values["spaces_to_underscores"]))
        self.invalid.setChecked(bool(values["remove_invalid_characters"]))
        self.collapse.setChecked(bool(values["collapse_separators"]))
        self.lowercase.setChecked(bool(values["lowercase"]))
        self.confirm.setChecked(bool(values["confirm_before_rename"]))
        self.recursive.setChecked(bool(values["recursive_folder_scan"]))
        self.logging.setChecked(bool(values["write_operation_log"]))

    def sync_language(self, language: str) -> None:
        populate_language_combo(self.language_combo, language, language)

    def save_values(self) -> None:
        values = {
            "theme": self.theme_combo.currentData() or "Dark Industrial",
            "language": self.language_combo.currentData() or "en",
            "spaces_to_underscores": self.spaces.isChecked(),
            "remove_invalid_characters": self.invalid.isChecked(),
            "collapse_separators": self.collapse.isChecked(),
            "lowercase": self.lowercase.isChecked(),
            "confirm_before_rename": self.confirm.isChecked(),
            "recursive_folder_scan": self.recursive.isChecked(),
            "write_operation_log": self.logging.isChecked(),
        }
        try:
            self.settings.save(values)
            app = QApplication.instance()
            if app:
                app.setStyleSheet(
                    GRAPHITE_THEME
                    if values["theme"] == "High Contrast Graphite"
                    else DARK_THEME
                )
            if self.language_callback:
                self.language_callback(values["language"])
            self.status_callback(t("Settings saved."))
            QMessageBox.information(self, t("Settings saved"), t("Preferences were saved locally."))
        except OSError as exc:
            QMessageBox.critical(self, t("Could not save settings"), str(exc))

    def open_data_folder(self) -> None:
        self.paths.root.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(self.paths.root)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(self.paths.root)])
            else:
                subprocess.Popen(["xdg-open", str(self.paths.root)])
        except (OSError, AttributeError) as exc:
            QMessageBox.warning(self, t("Cannot open folder"), str(exc))
