from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMessageBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from chernozem_forge.services.profile_store import ProfileError, ProfileStore
from chernozem_forge.services.i18n import t
from chernozem_forge.ui.common import action_button, card, eyebrow, subtle, title


class PresetsPage(QWidget):
    def __init__(self, profiles: ProfileStore, active_profile: str, profile_changed, status_callback, parent=None):
        super().__init__(parent)
        self.profiles = profiles
        self.profile_changed = profile_changed
        self.status_callback = status_callback
        self.current_profile = ""
        self.current_is_builtin = False
        self._build_ui()
        self.refresh_profiles(active_profile)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(14)
        root.addWidget(eyebrow("LIBRARY / RULES"))
        root.addWidget(title("Naming Presets"))
        root.addWidget(subtle("Built-in engine profiles are read-only. Copy a profile to customize its naming and texture conventions."))

        top_card, tl = card()
        row = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.setProperty("forge_skip_item_translation", True)
        self.profile_combo.currentTextChanged.connect(self.load_selected_profile)
        row.addWidget(QLabel("PROFILE"))
        row.addWidget(self.profile_combo, 1)
        self.new_button = action_button("New custom profile")
        self.new_button.clicked.connect(self.new_profile)
        self.copy_button = action_button("Copy profile")
        self.copy_button.clicked.connect(self.copy_profile)
        self.delete_button = action_button("Delete", quiet=True)
        self.delete_button.clicked.connect(self.delete_profile)
        row.addWidget(self.new_button)
        row.addWidget(self.copy_button)
        row.addWidget(self.delete_button)
        tl.addLayout(row)

        self.readonly_note = subtle("STANDARD ENGINE PROFILE — READ ONLY. Create a custom profile to change these conventions.")
        self.readonly_note.setWordWrap(True)
        tl.addWidget(self.readonly_note)
        fields = QFormLayout()
        self.profile_name = QLineEdit()
        self.engine_target = QLineEdit()
        self.description = QLineEdit()
        fields.addRow("Profile name", self.profile_name)
        fields.addRow("Engine / project target", self.engine_target)
        fields.addRow("Description", self.description)
        tl.addLayout(fields)
        root.addWidget(top_card)

        cat_card, cl = card()
        head = QHBoxLayout()
        head.addWidget(eyebrow("ASSET CATEGORIES / PREFIXES"))
        head.addStretch(1)
        self.add_category_button = action_button("Add category")
        self.add_category_button.clicked.connect(lambda: self._add_row(self.categories, 2))
        self.remove_category_button = action_button("Remove selected", quiet=True)
        self.remove_category_button.clicked.connect(lambda: self._remove_row(self.categories))
        head.addWidget(self.add_category_button)
        head.addWidget(self.remove_category_button)
        cl.addLayout(head)
        self.categories = QTableWidget(0, 2)
        self.categories.setHorizontalHeaderLabels(["CATEGORY", "PREFIX"])
        self._configure_table(self.categories)
        cl.addWidget(self.categories)
        root.addWidget(cat_card)

        tex_card, xl = card()
        thead = QHBoxLayout()
        thead.addWidget(eyebrow("TEXTURE MAPS / PREFIXES / SUFFIXES"))
        thead.addStretch(1)
        self.add_map_button = action_button("Add map")
        self.add_map_button.clicked.connect(lambda: self._add_row(self.texture_maps, 4))
        self.remove_map_button = action_button("Remove selected", quiet=True)
        self.remove_map_button.clicked.connect(lambda: self._remove_row(self.texture_maps))
        thead.addWidget(self.add_map_button)
        thead.addWidget(self.remove_map_button)
        xl.addLayout(thead)
        self.texture_maps = QTableWidget(0, 4)
        self.texture_maps.setHorizontalHeaderLabels(["MAP TYPE", "PREFIX", "SUFFIX", "ENABLED"])
        self._configure_table(self.texture_maps)
        xl.addWidget(self.texture_maps)
        root.addWidget(tex_card)

        workflow_card, wl = card()
        wl.addWidget(eyebrow("TEXTURE PIPELINE / PROFILE DEFAULTS"))
        workflow_form = QFormLayout()
        self.normal_convention = QComboBox()
        self.normal_convention.addItem("DirectX", "DirectX")
        self.normal_convention.addItem("OpenGL", "OpenGL")
        self.pbr_workflow = QComboBox()
        self.pbr_workflow.addItem("Metallic / Roughness", "Metallic-Roughness")
        self.pbr_workflow.addItem("Specular / Glossiness", "Specular-Glossiness")
        self.packed_layout = QComboBox()
        self.packed_layout.addItem("Separate maps", "Separate")
        self.packed_layout.addItem("ORM · AO / Roughness / Metallic", "ORM")
        self.packed_layout.addItem("Metallic / Smoothness", "Metallic-Smoothness")
        self.packed_layout.addItem("Custom channels", "Custom")
        workflow_form.addRow("Normal map convention", self.normal_convention)
        workflow_form.addRow("PBR workflow", self.pbr_workflow)
        workflow_form.addRow("Packed map layout", self.packed_layout)
        wl.addLayout(workflow_form)
        wl.addWidget(subtle("These are CHERNOZEM FORGE profile presets. Confirm them against your project's import settings."))
        root.addWidget(workflow_card)

        actions = QHBoxLayout()
        self.save_button = action_button("Save profile", primary=True)
        self.save_button.clicked.connect(self.save_profile)
        self.import_button = action_button("Import JSON…")
        self.import_button.clicked.connect(self.import_profile)
        self.export_button = action_button("Export JSON…")
        self.export_button.clicked.connect(self.export_profile)
        actions.addWidget(self.save_button)
        actions.addWidget(self.import_button)
        actions.addWidget(self.export_button)
        actions.addStretch(1)
        root.addLayout(actions)
        root.addStretch(1)

    @staticmethod
    def _configure_table(table: QTableWidget):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(
            QTableWidget.EditTrigger.DoubleClicked
            | QTableWidget.EditTrigger.EditKeyPressed
            | QTableWidget.EditTrigger.AnyKeyPressed
        )
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, table.columnCount()):
            table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        table.setMinimumHeight(170)

    def refresh_profiles(self, active_name: str | None = None):
        names = [p["name"] for p in self.profiles.list_profiles()]
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItems(names)
        self.profile_combo.blockSignals(False)
        wanted = active_name or self.current_profile
        if wanted in names:
            self.profile_combo.setCurrentText(wanted)
        elif names:
            self.profile_combo.setCurrentIndex(0)
        if self.profile_combo.currentText():
            self.load_selected_profile(self.profile_combo.currentText())

    def load_selected_profile(self, name: str):
        if not name:
            return
        try:
            profile = self.profiles.get(name)
        except ProfileError:
            return
        self.current_profile = name
        self.current_is_builtin = bool(profile.get("built_in", False))
        self.profile_name.setText(profile["name"])
        self.engine_target.setText(profile.get("engine_target", ""))
        self.description.setText(profile.get("description", ""))

        self.categories.setRowCount(0)
        for row in profile.get("categories", []):
            index = self.categories.rowCount()
            self.categories.insertRow(index)
            self.categories.setItem(index, 0, QTableWidgetItem(row["name"]))
            self.categories.setItem(index, 1, QTableWidgetItem(row["prefix"]))

        self.texture_maps.setRowCount(0)
        for row in profile.get("texture_maps", []):
            index = self.texture_maps.rowCount()
            self.texture_maps.insertRow(index)
            self.texture_maps.setItem(index, 0, QTableWidgetItem(row["name"]))
            self.texture_maps.setItem(index, 1, QTableWidgetItem(row.get("prefix", "")))
            self.texture_maps.setItem(index, 2, QTableWidgetItem(row["suffix"]))
            enabled = QTableWidgetItem()
            enabled.setFlags(enabled.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            enabled.setCheckState(Qt.CheckState.Checked if row.get("enabled", True) else Qt.CheckState.Unchecked)
            self.texture_maps.setItem(index, 3, enabled)

        workflows = profile.get("texture_workflows", {})
        for combo, value, fallback in (
            (self.normal_convention, workflows.get("normal_convention", "DirectX"), "DirectX"),
            (self.pbr_workflow, workflows.get("pbr_workflow", "Metallic-Roughness"), "Metallic-Roughness"),
            (self.packed_layout, workflows.get("packed_layout", "Separate"), "Separate"),
        ):
            index = combo.findData(value)
            combo.setCurrentIndex(index if index >= 0 else combo.findData(fallback))

        self._set_editor_locked(self.current_is_builtin)

    def _set_editor_locked(self, locked: bool):
        self.readonly_note.setVisible(locked)
        self.profile_name.setReadOnly(locked)
        self.engine_target.setReadOnly(locked)
        self.description.setReadOnly(locked)
        self.normal_convention.setEnabled(not locked)
        self.pbr_workflow.setEnabled(not locked)
        self.packed_layout.setEnabled(not locked)
        self.categories.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers if locked else (
            QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.EditKeyPressed | QTableWidget.EditTrigger.AnyKeyPressed
        ))
        self.texture_maps.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers if locked else (
            QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.EditKeyPressed | QTableWidget.EditTrigger.AnyKeyPressed
        ))
        for row in range(self.texture_maps.rowCount()):
            item = self.texture_maps.item(row, 3)
            if item:
                flags = item.flags()
                if locked:
                    flags &= ~Qt.ItemFlag.ItemIsUserCheckable
                else:
                    flags |= Qt.ItemFlag.ItemIsUserCheckable
                item.setFlags(flags)
        for widget in (
            self.add_category_button, self.remove_category_button,
            self.add_map_button, self.remove_map_button, self.save_button,
        ):
            widget.setEnabled(not locked)
        self.delete_button.setEnabled(not locked)
        self.copy_button.setEnabled(True)

    @staticmethod
    def _add_row(table: QTableWidget, columns: int):
        index = table.rowCount()
        table.insertRow(index)
        for column in range(columns):
            if columns in {3, 4} and column == columns - 1:
                item = QTableWidgetItem()
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                table.setItem(index, column, item)
            else:
                table.setItem(index, column, QTableWidgetItem(""))
        table.setCurrentCell(index, 0)
        table.editItem(table.item(index, 0))

    @staticmethod
    def _remove_row(table: QTableWidget):
        rows = sorted({index.row() for index in table.selectionModel().selectedRows()}, reverse=True)
        for row in rows:
            table.removeRow(row)

    def _table_values(self):
        categories = []
        maps = []
        for row in range(self.categories.rowCount()):
            categories.append({
                "name": self.categories.item(row, 0).text().strip() if self.categories.item(row, 0) else "",
                "prefix": self.categories.item(row, 1).text().strip() if self.categories.item(row, 1) else "",
            })
        for row in range(self.texture_maps.rowCount()):
            enabled = self.texture_maps.item(row, 3)
            maps.append({
                "name": self.texture_maps.item(row, 0).text().strip() if self.texture_maps.item(row, 0) else "",
                "prefix": self.texture_maps.item(row, 1).text().strip() if self.texture_maps.item(row, 1) else "",
                "suffix": self.texture_maps.item(row, 2).text().strip() if self.texture_maps.item(row, 2) else "",
                "enabled": bool(enabled and enabled.checkState() == Qt.CheckState.Checked),
            })
        return categories, maps

    def save_profile(self):
        if self.current_is_builtin:
            QMessageBox.information(self, t("Profile is read-only"), t("Standard engine profiles cannot be modified. Create a custom profile first."))
            return
        categories, maps = self._table_values()
        data = {
            "schema_version": 1,
            "name": self.profile_name.text().strip(),
            "engine_target": self.engine_target.text().strip(),
            "description": self.description.text().strip(),
            "categories": categories,
            "texture_maps": maps,
            "texture_workflows": {
                "normal_convention": self.normal_convention.currentData(),
                "pbr_workflow": self.pbr_workflow.currentData(),
                "packed_layout": self.packed_layout.currentData(),
            },
        }
        try:
            saved = self.profiles.save(data, previous_name=self.current_profile or None)
            self.current_profile = saved["name"]
            self.refresh_profiles(saved["name"])
            self.profile_changed(saved["name"])
            self.status_callback(f"{t('Profile saved: ')}{saved['name']}")
        except (ProfileError, OSError) as exc:
            QMessageBox.warning(self, t("Profile not saved"), t(str(exc)))

    def new_profile(self):
        base = t("New Profile")
        names = {profile["name"].casefold() for profile in self.profiles.list_profiles()}
        name = base
        number = 2
        while name.casefold() in names:
            name = f"{base} {number}"
            number += 1
        try:
            template = self.profiles.get(self.current_profile) if self.current_profile else {"categories": [], "texture_maps": [], "engine_target": "Custom project"}
        except ProfileError:
            template = {"categories": [], "texture_maps": [], "engine_target": "Custom project"}
        data = {
            "schema_version": 1,
            "name": name,
            "engine_target": template.get("engine_target", "Custom project"),
            "description": t("Custom copy of ") + (self.current_profile or "engine profile"),
            "categories": [dict(row) for row in template.get("categories", [])],
            "texture_maps": [dict(row) for row in template.get("texture_maps", [])],
            "texture_workflows": dict(template.get("texture_workflows", {})),
        }
        try:
            saved = self.profiles.save(data)
            self.refresh_profiles(saved["name"])
            self.profile_changed(saved["name"])
            self.profile_name.setFocus()
            self.profile_name.selectAll()
        except (ProfileError, OSError) as exc:
            QMessageBox.warning(self, t("Cannot create profile"), t(str(exc)))

    def copy_profile(self):
        """Clone the selected built-in or custom profile with a stable Copy name."""
        if not self.current_profile:
            return
        try:
            saved = self.profiles.clone_as_copy(self.current_profile)
            self.refresh_profiles(saved["name"])
            self.profile_changed(saved["name"])
            self.status_callback(f"{t('Profile copied: ')}{saved['name']}")
        except (ProfileError, OSError) as exc:
            QMessageBox.warning(self, t("Cannot copy profile"), t(str(exc)))

    def delete_profile(self):
        name = self.current_profile
        if not name or self.current_is_builtin:
            return
        if QMessageBox.question(self, t("Delete profile"), f"{t('Delete profile prefix')}{name}{t('Delete profile suffix')}") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.profiles.delete(name)
            self.refresh_profiles("CRYENGINE")
            self.profile_changed(self.profile_combo.currentText())
            self.status_callback(f"{t('Profile deleted: ')}{name}")
        except (ProfileError, OSError) as exc:
            QMessageBox.warning(self, t("Cannot delete profile"), t(str(exc)))

    def import_profile(self):
        filename, _ = QFileDialog.getOpenFileName(self, t("Import naming profile"), filter=t("JSON files (*.json)"))
        if not filename:
            return
        try:
            preview_data = json.loads(Path(filename).read_text(encoding="utf-8"))
            incoming_name = str(preview_data.get("name", "")).strip() if isinstance(preview_data, dict) else ""
            if self.profiles.is_builtin(incoming_name):
                raise ProfileError("Standard engine profiles cannot be replaced by imported files.")
            existing = {profile["name"].casefold() for profile in self.profiles.list_profiles()}
            if incoming_name.casefold() in existing and QMessageBox.question(self, t("Replace profile"), f"{t('Existing profile prefix')}{incoming_name}{t('Existing profile suffix')}") != QMessageBox.StandardButton.Yes:
                return
            saved = self.profiles.import_file(Path(filename))
            self.refresh_profiles(saved["name"])
            self.profile_changed(saved["name"])
            self.status_callback(f"{t('Imported profile: ')}{saved['name']}")
        except (ProfileError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, t("Import failed"), t(str(exc)))

    def export_profile(self):
        if not self.current_profile:
            return
        filename, _ = QFileDialog.getSaveFileName(self, t("Export naming profile"), f"{self.current_profile}.json", t("JSON files (*.json)"))
        if not filename:
            return
        try:
            self.profiles.export_file(self.current_profile, Path(filename))
            self.status_callback(f"{t('Exported profile: ')}{self.current_profile}")
        except (ProfileError, OSError) as exc:
            QMessageBox.warning(self, t("Export failed"), t(str(exc)))
