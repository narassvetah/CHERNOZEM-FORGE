from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from chernozem_forge.services.i18n import t
from chernozem_forge.services.naming import build_asset_name, normalize_suffix
from chernozem_forge.services.row_range import inclusive_row_indices
from chernozem_forge.services.profile_store import ProfileStore
from chernozem_forge.services.rename_service import RenameError, RenameItem, RenameService
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.ui.common import action_button, card, eyebrow, subtle, title
from chernozem_forge.styles.industrial_style import style_combo_popups


class BatchRenamePage(QWidget):
    """Batch rename workspace with profile-aware, per-file overrides."""

    def __init__(self, profiles: ProfileStore, settings: SettingsStore, renamer: RenameService,
                 status_callback, parent=None):
        super().__init__(parent)
        self.profiles = profiles
        self.settings = settings
        self.renamer = renamer
        self.status_callback = status_callback
        self.profile: dict = {}
        self.files: list[Path] = []
        self.preview_items: list[RenameItem] = []
        self._row_editors: dict[str, tuple[QComboBox, QLineEdit, QLineEdit]] = {}
        self._building_rows = False
        self._build_ui()
        self.reload_profile(self.profiles.get(self.settings.values["active_profile"]))

    @staticmethod
    def _key(path: Path) -> str:
        return str(path.resolve()).casefold()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(14)
        root.addWidget(title("Assets"))
        root.addWidget(subtle(
            "Prepare asset names, assign profile prefixes and reusable suffixes, preview every change, then apply safely."
        ))

        source_card, source_layout = card()
        source_layout.addWidget(eyebrow("SOURCE FILES"))
        source_buttons = QHBoxLayout()
        self.add_files_button = action_button("Add files…")
        self.add_files_button.clicked.connect(self.add_files)
        self.add_folder_button = action_button("Add folder…")
        self.add_folder_button.clicked.connect(self.add_folder)
        self.remove_button = action_button("Remove selected", quiet=True)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button = action_button("Clear", quiet=True)
        self.clear_button.clicked.connect(self.clear_files)
        for button in (self.add_files_button, self.add_folder_button,
                       self.remove_button, self.clear_button):
            source_buttons.addWidget(button)
        source_buttons.addStretch(1)
        source_layout.addLayout(source_buttons)
        self.recursive_check = QCheckBox("Include subfolders when adding a folder")
        self.recursive_check.setChecked(bool(self.settings.values["recursive_folder_scan"]))
        self.recursive_check.toggled.connect(self._save_recursive_setting)
        source_layout.addWidget(self.recursive_check)
        self.source_summary = subtle("No files selected.")
        source_layout.addWidget(self.source_summary)
        root.addWidget(source_card)

        rules_card, rules_layout = card()
        rules_layout.addWidget(eyebrow("DEFAULT RULES / APPLY TO RANGE"))
        fields = QFormLayout()
        self.category = QComboBox()
        self.suffix = QLineEdit()
        self.suffix.setPlaceholderText("Optional suffix, e.g. _lod0")
        self.suffix.editingFinished.connect(self._normalize_default_suffix)
        self.suffix.textChanged.connect(self.rebuild_preview)
        suffix_tools = QHBoxLayout()
        suffix_tools.setContentsMargins(0, 0, 0, 0)
        suffix_tools.addWidget(self.suffix, 1)
        self.saved_suffix_combo = QComboBox()
        self.saved_suffix_combo.setMinimumWidth(150)
        self.saved_suffix_combo.addItem(t("Saved suffixes"), None)
        self.saved_suffix_combo.currentIndexChanged.connect(self._use_saved_suffix)
        suffix_tools.addWidget(self.saved_suffix_combo)
        self.save_suffix_button = action_button("Save suffix")
        self.save_suffix_button.clicked.connect(self.save_current_suffix)
        suffix_tools.addWidget(self.save_suffix_button)
        self.replace_from = QLineEdit()
        self.replace_from.setPlaceholderText("Text to replace")
        self.replace_to = QLineEdit()
        self.replace_to.setPlaceholderText("Replacement")
        self.category.currentIndexChanged.connect(self.rebuild_preview)
        self.replace_from.textChanged.connect(self.rebuild_preview)
        self.replace_to.textChanged.connect(self.rebuild_preview)
        fields.addRow("Default prefix / category", self.category)
        fields.addRow("Default suffix", suffix_tools)
        fields.addRow("Replace text", self.replace_from)
        fields.addRow("Replacement", self.replace_to)
        rules_layout.addLayout(fields)

        name_range_row = QHBoxLayout()
        self.bulk_name_edit = QLineEdit()
        self.bulk_name_edit.setPlaceholderText(t("Enter a name to apply to the selected row range"))
        name_range_row.addWidget(QLabel(t("Name")))
        name_range_row.addWidget(self.bulk_name_edit, 1)
        rules_layout.addLayout(name_range_row)

        row_range_controls = QHBoxLayout()
        row_range_controls.setSpacing(10)
        row_range_controls.addWidget(QLabel(t("From row")))
        self.apply_range_from = QSpinBox()
        self.apply_range_from.setRange(1, 1)
        self.apply_range_from.setMinimumWidth(82)
        row_range_controls.addWidget(self.apply_range_from)
        row_range_controls.addWidget(QLabel(t("To row")))
        self.apply_range_to = QSpinBox()
        self.apply_range_to.setRange(1, 1)
        self.apply_range_to.setMinimumWidth(82)
        row_range_controls.addWidget(self.apply_range_to)
        row_range_controls.addStretch(1)
        self.apply_range_from.valueChanged.connect(self._on_range_start_changed)
        self.apply_range_to.valueChanged.connect(self._on_range_end_changed)
        rules_layout.addLayout(row_range_controls)

        range_actions = QHBoxLayout()
        self.apply_name_button = action_button("Apply name")
        self.apply_name_button.clicked.connect(self.apply_name_to_rows)
        self.apply_prefix_button = action_button("Apply default prefix")
        self.apply_prefix_button.clicked.connect(self.apply_prefix_to_rows)
        self.apply_suffix_button = action_button("Apply suffix")
        self.apply_suffix_button.clicked.connect(self.apply_suffix_to_rows)
        range_actions.addWidget(self.apply_name_button)
        range_actions.addWidget(self.apply_prefix_button)
        range_actions.addWidget(self.apply_suffix_button)
        range_actions.addStretch(1)
        rules_layout.addLayout(range_actions)
        root.addWidget(rules_card)

        table_card, table_layout = card()
        header = QHBoxLayout()
        header.addWidget(eyebrow("CHANGE PREVIEW"))
        header.addStretch(1)
        self.count_label = QLabel("0 items")
        self.count_label.setObjectName("Mono")
        header.addWidget(self.count_label)
        table_layout.addLayout(header)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "CURRENT ASSET", "PROFILE PREFIX", "ASSET NAME", "SUFFIX",
            "NEW ASSET NAME", "STATUS", "DETAILS",
        ])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        for column, width in ((0, 125), (1, 120), (2, 130), (3, 85), (4, 145), (5, 75)):
            self.table.setColumnWidth(column, width)
        self.table.setMinimumHeight(300)
        self.table.verticalHeader().setDefaultSectionSize(46)
        table_layout.addWidget(self.table)

        actions = QHBoxLayout()
        self.apply_button = action_button("Apply rename", primary=True)
        self.apply_button.clicked.connect(self.apply_rename)
        self.apply_button.setEnabled(False)
        self.undo_button = action_button("Undo last operation")
        self.undo_button.clicked.connect(self.undo_last)
        self.history_button = action_button("View operation history", quiet=True)
        self.history_button.clicked.connect(self.show_history)
        actions.addWidget(self.apply_button)
        actions.addWidget(self.undo_button)
        actions.addWidget(self.history_button)
        actions.addStretch(1)
        table_layout.addLayout(actions)
        root.addWidget(table_card)
        root.addStretch(1)
        self._refresh_saved_suffixes()

    def reload_profile(self, profile: dict) -> None:
        self.profile = profile
        self.category.blockSignals(True)
        previous = self.category.currentData()
        self.category.clear()
        self.category.addItem(t("No prefix"), {"prefix": ""})
        for category in profile.get("categories", []):
            self.category.addItem(
                f"{category['name']} · {category['prefix']}", category
            )
        self.category.blockSignals(False)
        if previous:
            index = next((i for i in range(self.category.count())
                          if (self.category.itemData(i) or {}).get("name") == previous.get("name")), -1)
            if index >= 0:
                self.category.setCurrentIndex(index)
        self._rebuild_table_rows()

    def retranslate(self) -> None:
        self.rebuild_preview()

    def _save_recursive_setting(self, checked: bool) -> None:
        self.settings.values["recursive_folder_scan"] = bool(checked)
        try:
            self.settings.save()
        except OSError:
            self.status_callback(t("Could not persist folder scan preference."))

    def add_files(self) -> None:
        filenames, _ = QFileDialog.getOpenFileNames(self, t("Select asset files"))
        if filenames:
            self._add_paths([Path(name) for name in filenames])

    def add_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, t("Select folder"))
        if not folder:
            return
        root = Path(folder)
        paths = root.rglob("*") if self.recursive_check.isChecked() else root.iterdir()
        self._add_paths([path for path in paths if path.is_file()])

    def _add_paths(self, paths: list[Path]) -> None:
        known = {self._key(path) for path in self.files}
        for path in paths:
            key = self._key(path)
            if path.is_file() and key not in known:
                self.files.append(path)
                known.add(key)
        self._rebuild_table_rows()

    def remove_selected(self) -> None:
        indices = sorted(
            {index.row() for index in self.table.selectionModel().selectedRows()},
            reverse=True,
        )
        for index in indices:
            if 0 <= index < len(self.files):
                self.files.pop(index)
        self._rebuild_table_rows()

    def clear_files(self) -> None:
        self.files.clear()
        self._row_editors.clear()
        self._rebuild_table_rows()

    def _new_prefix_combo(self, selected: dict | None = None) -> QComboBox:
        combo = QComboBox()
        combo.setMinimumHeight(36)
        combo.addItem(t("No prefix"), {"prefix": ""})
        for category in self.profile.get("categories", []):
            combo.addItem(f"{category['name']} · {category['prefix']}", category)
        if not combo.count():
            combo.addItem(t("No prefix"), {"prefix": ""})
        default = selected or self.category.currentData() or {"prefix": ""}
        index = next((i for i in range(combo.count())
                      if (combo.itemData(i) or {}).get("name") == default.get("name")
                      and (combo.itemData(i) or {}).get("prefix") == default.get("prefix")), 0)
        combo.setCurrentIndex(index)
        return combo

    def _rebuild_table_rows(self) -> None:
        # Snapshot row-specific choices before Qt disposes the cell widgets. This
        # keeps manual overrides intact when files are added/removed or profiles reload.
        previous_values: dict[str, tuple[dict, str, str]] = {}
        for key, editors in self._row_editors.items():
            prefix_data = editors[0].currentData() or {"prefix": ""}
            previous_values[key] = (
                dict(prefix_data),
                editors[1].text(),
                editors[2].text(),
            )

        self._building_rows = True
        self.table.setRowCount(0)
        self._row_editors.clear()
        for row, source in enumerate(self.files):
            self.table.insertRow(row)
            self.table.setRowHeight(row, 46)
            current_asset = QTableWidgetItem(source.stem)
            current_asset.setToolTip(source.name)
            self.table.setItem(row, 0, current_asset)
            previous = previous_values.get(self._key(source))
            prefix_combo = self._new_prefix_combo(previous[0] if previous else None)
            name_edit = QLineEdit(previous[1] if previous else "")
            name_edit.setMinimumHeight(34)
            name_edit.setPlaceholderText(source.stem)
            suffix_edit = QLineEdit(previous[2] if previous else "")
            suffix_edit.setMinimumHeight(34)
            suffix_edit.setPlaceholderText(self.suffix.text() or "—")
            prefix_combo.currentIndexChanged.connect(self._editor_value_changed)
            name_edit.editingFinished.connect(self._editor_value_changed)
            suffix_edit.editingFinished.connect(lambda edit=suffix_edit: self._normalize_row_suffix(edit))
            self.table.setCellWidget(row, 1, prefix_combo)
            self.table.setCellWidget(row, 2, name_edit)
            self.table.setCellWidget(row, 3, suffix_edit)
            self._row_editors[self._key(source)] = (prefix_combo, name_edit, suffix_edit)
        self._sync_apply_range_limits(len(self.files))
        self._building_rows = False
        style_combo_popups(self.table)
        self.rebuild_preview()

    def _editor_value_changed(self, *_):
        if not self._building_rows:
            self.rebuild_preview()

    def _normalize_default_suffix(self) -> None:
        normalized = normalize_suffix(self.suffix.text())
        if normalized != self.suffix.text():
            self.suffix.setText(normalized)
        self.rebuild_preview()

    def _normalize_row_suffix(self, editor: QLineEdit) -> None:
        normalized = normalize_suffix(editor.text())
        if normalized != editor.text():
            editor.setText(normalized)
        self.rebuild_preview()

    def _refresh_saved_suffixes(self) -> None:
        current = self.saved_suffix_combo.currentData() if hasattr(self, "saved_suffix_combo") else None
        self.saved_suffix_combo.blockSignals(True)
        self.saved_suffix_combo.clear()
        self.saved_suffix_combo.addItem(t("Saved suffixes"), None)
        for suffix in self.settings.values.get("saved_suffixes", []):
            self.saved_suffix_combo.addItem(suffix, suffix)
        index = self.saved_suffix_combo.findData(current)
        self.saved_suffix_combo.setCurrentIndex(index if index >= 0 else 0)
        self.saved_suffix_combo.blockSignals(False)

    def _use_saved_suffix(self, index: int) -> None:
        value = self.saved_suffix_combo.itemData(index)
        if value:
            self.suffix.setText(value)
            self.rebuild_preview()

    def save_current_suffix(self) -> None:
        suffix = normalize_suffix(self.suffix.text())
        if not suffix:
            QMessageBox.information(self, t("Save suffix"), t("Enter a suffix before saving it."))
            return
        self.suffix.setText(suffix)
        saved = list(self.settings.values.get("saved_suffixes", []))
        if suffix.casefold() not in {item.casefold() for item in saved}:
            saved.append(suffix)
        self.settings.values["saved_suffixes"] = saved
        try:
            self.settings.save()
        except OSError as exc:
            QMessageBox.warning(self, t("Save suffix"), str(exc))
            return
        self._refresh_saved_suffixes()
        index = self.saved_suffix_combo.findData(suffix)
        if index >= 0:
            self.saved_suffix_combo.setCurrentIndex(index)
        self.status_callback(f"{t('Saved suffix: ')}{suffix}")

    def _on_range_start_changed(self, value: int) -> None:
        if value > self.apply_range_to.value():
            self.apply_range_to.setValue(value)

    def _on_range_end_changed(self, value: int) -> None:
        if value < self.apply_range_from.value():
            self.apply_range_from.setValue(value)

    def _sync_apply_range_limits(self, item_count: int) -> None:
        maximum = max(1, item_count)
        start = min(self.apply_range_from.value(), maximum)
        end = min(self.apply_range_to.value(), maximum)
        if start > end:
            start = end
        for spin, value in ((self.apply_range_from, start), (self.apply_range_to, end)):
            previous = spin.blockSignals(True)
            spin.setRange(1, maximum)
            spin.setValue(value)
            spin.blockSignals(previous)
        enabled = item_count > 0
        self.apply_name_button.setEnabled(enabled)
        self.apply_prefix_button.setEnabled(enabled)
        self.apply_suffix_button.setEnabled(enabled)

    def _selected_file_rows(self) -> range:
        return inclusive_row_indices(
            self.apply_range_from.value(), self.apply_range_to.value(), len(self.files)
        )

    def apply_name_to_rows(self) -> None:
        name = self.bulk_name_edit.text().strip()
        if not name:
            return
        for row in self._selected_file_rows():
            source = self.files[row]
            editor = self._row_editors.get(self._key(source))
            if editor:
                editor[1].setText(name)
        self.rebuild_preview()

    def apply_prefix_to_rows(self) -> None:
        default = self.category.currentData() or {"prefix": ""}
        for row in self._selected_file_rows():
            source = self.files[row]
            editor = self._row_editors.get(self._key(source))
            if not editor:
                continue
            combo = editor[0]
            index = next((i for i in range(combo.count())
                          if (combo.itemData(i) or {}).get("name") == default.get("name")
                          and (combo.itemData(i) or {}).get("prefix") == default.get("prefix")), 0)
            combo.setCurrentIndex(index)
        self.rebuild_preview()

    def apply_suffix_to_rows(self) -> None:
        suffix = normalize_suffix(self.suffix.text())
        if not suffix:
            return
        self.suffix.setText(suffix)
        for row in self._selected_file_rows():
            source = self.files[row]
            editor = self._row_editors.get(self._key(source))
            if editor:
                editor[2].setText(suffix)
        self.rebuild_preview()

    def _pairs(self) -> list[tuple[Path, Path]]:
        options = self.settings.naming_options()
        pairs: list[tuple[Path, Path]] = []
        for source in self.files:
            editors = self._row_editors.get(self._key(source))
            category = (editors[0].currentData() if editors else None) or self.category.currentData() or {"prefix": ""}
            prefix = str(category.get("prefix", ""))
            name_override = editors[1].text().strip() if editors else ""
            row_suffix = editors[2].text().strip() if editors else ""
            suffix = row_suffix or self.suffix.text().strip()
            base = name_override or source.stem
            if self.replace_from.text():
                base = base.replace(self.replace_from.text(), self.replace_to.text())
            new_name = build_asset_name(base, prefix=prefix, suffix=suffix, options=options)
            pairs.append((source, source.with_name(new_name + source.suffix)))
        return pairs

    def rebuild_preview(self, *_args) -> None:
        try:
            self.preview_items = self.renamer.preview(self._pairs()) if self.files else []
        except ValueError as exc:
            self.preview_items = []
            self.source_summary.setText(f"{t('Cannot build preview: ')}{exc}")

        ready = 0
        blocked = 0
        for row, item in enumerate(self.preview_items):
            target_asset = QTableWidgetItem(item.target.stem)
            target_asset.setToolTip(item.target.name)
            self.table.setItem(row, 4, target_asset)
            self.table.setItem(row, 5, QTableWidgetItem(t(item.status)))
            self.table.setItem(row, 6, QTableWidgetItem(t(item.message)))
            if item.status == "READY":
                ready += 1
            elif item.status != "UNCHANGED":
                blocked += 1
        self.count_label.setText(
            f"{len(self.preview_items)} {t('items')}  ·  "
            f"{ready} {t('ready')}  ·  {blocked} {t('blocked')}"
        )
        if self.preview_items:
            self.source_summary.setText(
                f"{len(self.files)} {t('file(s) in preview. Nothing has been changed on disk.')}"
            )
        elif not self.files:
            self.source_summary.setText(t("No files selected."))
        self.apply_button.setEnabled(ready > 0 and blocked == 0)

    def apply_rename(self) -> None:
        if not self.preview_items:
            return
        ready = sum(item.status == "READY" for item in self.preview_items)
        if ready == 0:
            return
        if self.settings.values.get("confirm_before_rename", True):
            answer = QMessageBox.question(
                self, t("Confirm batch rename"),
                f"{t('Apply ')}{ready} {t('file rename(s)?\n\nAll changes are shown in the preview. Existing files will not be overwritten.')}"
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            previous_files = list(self.files)
            operation = self.renamer.apply(
                self.preview_items,
                write_log=bool(self.settings.values["write_operation_log"]),
            )
            changed = {
                str(Path(entry["source"]).resolve()).casefold(): Path(entry["target"])
                for entry in operation["entries"]
            }
            old_editors = dict(self._row_editors)
            self.files = [changed.get(self._key(path), path) for path in previous_files]
            self._row_editors = {
                self._key(new_path): old_editors[self._key(old_path)]
                for old_path, new_path in zip(previous_files, self.files)
                if self._key(old_path) in old_editors
            }
            renamed_count = len(operation["entries"])
            self.status_callback(f"{t('Batch rename complete: ')}{renamed_count} {t('file(s).')}")
            QMessageBox.information(
                self, t("Rename complete"),
                f"{t('Successfully renamed ')}{renamed_count} {t('file(s). The operation can be undone while the files remain unchanged.')}"
            )
            self._rebuild_table_rows()
        except (RenameError, OSError) as exc:
            QMessageBox.critical(self, t("Rename failed"), t(str(exc)))
            self.rebuild_preview()

    def undo_last(self) -> None:
        try:
            previous_files = list(self.files)
            operation = self.renamer.undo_last()
            restored = {
                str(Path(row["target"]).resolve()).casefold(): Path(row["source"])
                for row in operation.get("entries", [])
            }
            self.files = [restored.get(self._key(path), path) for path in previous_files]
            self.status_callback(f"{t('Undid rename operation ')}{operation['id'][:8]}.")
            self._rebuild_table_rows()
            QMessageBox.information(
                self, t("Undo complete"),
                f"{t('Restored ')}{len(restored)} {t('file(s) to their original names.')}"
            )
        except (RenameError, OSError) as exc:
            QMessageBox.warning(self, t("Undo unavailable"), t(str(exc)))

    def show_history(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle(t("Operation history"))
        dialog.resize(760, 440)
        layout = QVBoxLayout(dialog)
        history_text = QPlainTextEdit()
        history_text.setReadOnly(True)
        try:
            history = self.renamer.history()
        except RenameError as exc:
            history = []
            lines = [f"{t('Journal error: ')}{exc}"]
        else:
            lines = []
        for operation in history:
            lines.append(
                f"{operation.get('timestamp', '—')}  |  "
                f"{t(operation.get('status', 'unknown').upper())}  |  "
                f"{operation.get('id', '')[:8]}"
            )
            for entry in operation.get("entries", []):
                lines.append(f"  {Path(entry['source']).name}  →  {Path(entry['target']).name}")
            lines.append("")
        history_text.setPlainText("\n".join(lines) if lines else t("No rename operations have been recorded."))
        layout.addWidget(history_text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(t("Close"))
        buttons.rejected.connect(dialog.reject)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()
