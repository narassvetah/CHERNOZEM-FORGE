from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QItemSelection, QItemSelectionModel, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QSplitter, QSizePolicy, QWidget,
)

from chernozem_forge.services.naming import build_texture_name, texture_names
from chernozem_forge.services.i18n import t
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.services.texture_selection import resolve_right_click_selection, resolve_selected_row_index
from chernozem_forge.services.row_range import inclusive_row_indices
from chernozem_forge.services.rename_service import RenameError, RenameService
from chernozem_forge.services.profile_store import ProfileStore
from chernozem_forge.ui.common import action_button, card, eyebrow, subtle, title
from chernozem_forge.styles.industrial_style import style_combo_popups


class TextureAssignmentTable(QTableWidget):
    """Texture table with explicit Shift/Ctrl + right-click row selection."""

    rightClickRequested = Signal(int, QPoint)

    def __init__(self, rows: int, columns: int, parent=None):
        super().__init__(rows, columns, parent)
        self.selection_anchor_row = -1
        self._handling_right_click = False
        # Immutable snapshot of the rows resolved by the most recent custom
        # right-click gesture. QAction callbacks must not depend on Qt's
        # transient current-index/selection state while a menu is open.
        self.last_right_click_selected_rows: list[int] | None = None

    def _select_from_right_click(self, row: int, point: QPoint, modifiers) -> None:
        selected_rows = [index.row() for index in self.selectionModel().selectedRows()]
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            mode = "shift"
        elif modifiers & Qt.KeyboardModifier.ControlModifier:
            mode = "ctrl"
        else:
            mode = "plain"
        selected, anchor = resolve_right_click_selection(
            selected_rows, self.rowCount(), row, self.selection_anchor_row, mode
        )
        self.selection_anchor_row = anchor

        # Set the current cell without allowing QTableWidget to replace the
        # multi-row selection. Setting the current cell after ClearAndSelect
        # used to collapse the selection to the clicked row on some Qt builds.
        self._handling_right_click = True
        try:
            self.setCurrentCell(
                row, 0, QItemSelectionModel.SelectionFlag.NoUpdate
            )
        finally:
            self._handling_right_click = False

        selection = QItemSelection()
        for selected_row in sorted(selected):
            selection.select(
                self.model().index(selected_row, 0),
                self.model().index(selected_row, max(0, self.columnCount() - 1)),
            )
        if selected:
            flags = (
                QItemSelectionModel.SelectionFlag.ClearAndSelect
                | QItemSelectionModel.SelectionFlag.Rows
            )
            self.selectionModel().select(selection, flags)
        else:
            self.selectionModel().clearSelection()

        # The context menu uses this snapshot, not a selection that Qt may
        # change while the current index or editor widgets receive focus.
        self.last_right_click_selected_rows = sorted(selected)
        self.rightClickRequested.emit(row, point)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            point = event.position().toPoint()
            index = self.indexAt(point)
            if index.isValid():
                self._select_from_right_click(index.row(), point, event.modifiers())
                event.accept()
                return
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and not (
            event.modifiers()
            & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
        ):
            self.selection_anchor_row = self.currentRow()

    def eventFilter(self, watched, event):
        # Row editor widgets (the map combo and name edit) sit above the table
        # viewport, so forward right clicks from them into the table selection.
        if event.type() == QEvent.Type.MouseButtonPress and hasattr(watched, "mapTo"):
            point = watched.mapTo(self.viewport(), event.position().toPoint())
            index = self.indexAt(point)
            if index.isValid() and event.button() == Qt.MouseButton.RightButton:
                self._select_from_right_click(index.row(), point, event.modifiers())
                return True
            if index.isValid() and event.button() == Qt.MouseButton.LeftButton and not (
                event.modifiers()
                & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
            ):
                self.selection_anchor_row = index.row()
        return super().eventFilter(watched, event)


class TextureNamingPage(QWidget):
    def __init__(self, profiles: ProfileStore, settings: SettingsStore, renamer: RenameService, status_callback, parent=None):
        super().__init__(parent)
        self.profiles = profiles
        self.settings = settings
        self.renamer = renamer
        self.status_callback = status_callback
        self.profile: dict = {}
        self.map_checks: list[tuple[dict, QCheckBox]] = []
        self.existing_files: list[Path] = []
        self.existing_assignments: dict[str, dict | None] = {}
        self.existing_names: dict[str, str] = {}
        self.existing_prefixes: dict[str, str] = {}
        self.existing_prefix_enabled: dict[str, bool] = {}
        self.existing_preview = []
        self._rebuilding_existing = False
        self._build_ui()
        self.reload_profile(self.profiles.get(self.settings.values["active_profile"]))

    @staticmethod
    def _file_key(path: Path) -> str:
        return str(path.resolve()).casefold()

    def _active_texture_maps(self) -> list[dict]:
        return [row for row in self.profile.get("texture_maps", []) if row.get("enabled", True)]

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(16)
        root.addWidget(title("Texture Naming"))
        root.addWidget(subtle("Assign map types and asset names, then review the generated texture set."))

        input_card, il = card()
        il.addWidget(eyebrow("TEXTURE SET"))
        controls = QHBoxLayout()
        self.base_name = QLineEdit()
        self.base_name.setPlaceholderText("e.g. old_wooden_crate")
        self.base_name.textChanged.connect(self.update_preview)
        self.extension = QComboBox()
        self.extension.addItems([".tif", ".tiff", ".png", ".tga", ".dds", ".jpg", ".exr"])
        self.extension.currentIndexChanged.connect(self.update_preview)
        controls.addWidget(self.base_name, 1)
        controls.addWidget(self.extension)
        il.addLayout(controls)
        self.maps_container = QWidget()
        self.maps_layout = QGridLayout(self.maps_container)
        self.maps_layout.setContentsMargins(0, 0, 0, 0)
        self.maps_layout.setHorizontalSpacing(22)
        self.maps_layout.setVerticalSpacing(8)
        il.addWidget(self.maps_container)
        root.addWidget(input_card)

        preview_card, pl = card()
        pl.addWidget(eyebrow("GENERATED FILES"))
        self.preview_text = QPlainTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMinimumHeight(120)
        pl.addWidget(self.preview_text)
        actions = QHBoxLayout()
        self.copy_all_button = action_button("Copy all names", primary=True)
        self.copy_all_button.clicked.connect(self.copy_all)
        self.copy_selected_button = action_button("Copy selected line")
        self.copy_selected_button.clicked.connect(self.copy_selected)
        actions.addWidget(self.copy_all_button)
        actions.addWidget(self.copy_selected_button)
        actions.addStretch(1)
        pl.addLayout(actions)
        root.addWidget(preview_card)

        existing_card, el = card()
        el.addWidget(eyebrow("INDIVIDUAL TEXTURE ASSIGNMENT"))
        el.addWidget(subtle("Add texture files, choose a map suffix separately for every file, select a row to preview its image, then review all new names before applying."))
        file_actions = QHBoxLayout()
        self.choose_existing_button = action_button("Choose texture files…")
        self.choose_existing_button.clicked.connect(self.choose_existing_files)
        self.clear_existing_button = action_button("Clear", quiet=True)
        self.clear_existing_button.clicked.connect(self.clear_existing_files)
        file_actions.addWidget(self.choose_existing_button)
        file_actions.addWidget(self.clear_existing_button)
        file_actions.addStretch(1)
        self.existing_count = QLabel("0 files selected")
        self.existing_count.setObjectName("Mono")
        file_actions.addWidget(self.existing_count)
        el.addLayout(file_actions)

        name_controls = QHBoxLayout()
        self.apply_name_edit = QLineEdit()
        self.apply_name_edit.setPlaceholderText(t("Enter a shared base name (optional)"))
        name_controls.addWidget(QLabel(t("Base name")))
        name_controls.addWidget(self.apply_name_edit, 1)
        el.addLayout(name_controls)

        name_range_controls = QHBoxLayout()
        name_range_controls.setSpacing(10)
        name_range_controls.addWidget(QLabel(t("From row")))
        self.apply_name_from = QSpinBox()
        self.apply_name_from.setRange(1, 1)
        self.apply_name_from.setMinimumWidth(82)
        name_range_controls.addWidget(self.apply_name_from)
        name_range_controls.addWidget(QLabel(t("To row")))
        self.apply_name_to = QSpinBox()
        self.apply_name_to.setRange(1, 1)
        self.apply_name_to.setMinimumWidth(82)
        name_range_controls.addWidget(self.apply_name_to)
        self.apply_name_button = action_button("Apply to range", primary=True)
        self.apply_name_button.clicked.connect(self.apply_name_to_rows)
        name_range_controls.addWidget(self.apply_name_button)
        name_range_controls.addStretch(1)
        self.apply_name_from.valueChanged.connect(self._on_name_range_start_changed)
        self.apply_name_to.valueChanged.connect(self._on_name_range_end_changed)
        el.addLayout(name_range_controls)

        # Prefix is independently switchable per row; Map remains a separate
        # selector so existing per-file map assignment is preserved.
        self.existing_table = TextureAssignmentTable(0, 6)
        self.existing_table.setHorizontalHeaderLabels([
            "CURRENT ASSET", "PREFIX", "MAP", "TEXTURE NAME", "NEW TEXTURE NAME", "STATUS"
        ])
        self.existing_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.existing_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.existing_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.existing_table.setAlternatingRowColors(True)
        self.existing_table.horizontalHeader().setStretchLastSection(True)
        for column, width in ((0, 145), (1, 92), (2, 145), (3, 145), (4, 180)):
            self.existing_table.setColumnWidth(column, width)
        # Give the added-texture list a substantially taller default viewport
        # so roughly ten rows are visible without resizing. The splitter remains
        # available for optional user adjustment.
        self.existing_table.setMinimumHeight(500)
        self.existing_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.existing_table.verticalHeader().setDefaultSectionSize(46)
        self.existing_table.currentCellChanged.connect(self._on_existing_current_cell_changed)
        self.existing_table.rightClickRequested.connect(self._show_texture_context_menu)
        self.existing_table.setToolTip(t(
            "Shift + right-click selects a range; Ctrl + right-click toggles individual rows. "
            "Right-click a selected row to apply Prefix or Map to the selection."
        ))

        # The splitter owns both the texture table and the complete lower
        # information/action block. Moving the handle down therefore moves the
        # whole block below it down, rather than only resizing an isolated
        # preview widget while leaving the actions fixed in place.
        self.existing_splitter = QSplitter(Qt.Orientation.Vertical)
        self.existing_splitter.setObjectName("TextureAssignmentSplitter")
        self.existing_splitter.setChildrenCollapsible(False)
        self.existing_splitter.setCollapsible(0, False)
        self.existing_splitter.setCollapsible(1, False)
        self.existing_splitter.setHandleWidth(16)
        self.existing_splitter.setOpaqueResize(True)
        self.existing_splitter.setToolTip(t(
            "Drag the divider to resize the texture list."
        ))
        self.existing_splitter.addWidget(self.existing_table)

        lower_panel_widget = QWidget()
        lower_panel_widget.setObjectName("TextureAssignmentLowerPanel")
        lower_panel_widget.setMinimumHeight(205)
        lower_panel_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        lower_panel_layout = QVBoxLayout(lower_panel_widget)
        lower_panel_layout.setContentsMargins(2, 4, 2, 2)
        lower_panel_layout.setSpacing(8)

        image_panel_widget = QWidget()
        image_panel = QHBoxLayout(image_panel_widget)
        image_panel.setContentsMargins(0, 0, 0, 0)
        image_panel.setSpacing(12)
        self.image_preview = QLabel(t("Select a texture row to preview its image."))
        self.image_preview.setObjectName("TexturePreview")
        self.image_preview.setAlignment(Qt_AlignCenter)
        self.image_preview.setMinimumSize(120, 78)
        self.image_preview.setMaximumSize(250, 112)
        self.image_preview.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )
        self.image_preview.setWordWrap(True)
        self.image_preview.setScaledContents(False)
        image_panel.addWidget(self.image_preview, 0, Qt_AlignLeft)
        self.image_info = QLabel("—")
        self.image_info.setObjectName("Muted")
        self.image_info.setWordWrap(True)
        image_panel.addWidget(self.image_info, 1)
        image_panel.addStretch(1)
        image_panel_widget.setMinimumHeight(80)
        image_panel_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        lower_panel_layout.addWidget(image_panel_widget)
        lower_panel_layout.addWidget(subtle(
            "Shift + Right Click: select a range · Ctrl + Right Click: toggle rows · Right Click: Prefix / Map"
        ))
        lower_panel_layout.addWidget(subtle("Drag the divider to resize the texture list."))

        self.delete_originals_check = QCheckBox(t("Delete source textures"))
        self.delete_originals_check.setChecked(True)
        self.delete_originals_check.setToolTip(t(
            "When enabled, files are renamed in place. When disabled, renamed copies are created and originals are kept."
        ))
        lower_panel_layout.addWidget(self.delete_originals_check)

        self.apply_existing_button = action_button("Apply texture assignments", primary=True)
        self.apply_existing_button.clicked.connect(self.apply_existing_suffix)
        self.apply_existing_button.setEnabled(False)
        lower_panel_layout.addWidget(self.apply_existing_button)

        self.existing_splitter.addWidget(lower_panel_widget)
        self.existing_splitter.setStretchFactor(0, 4)
        self.existing_splitter.setStretchFactor(1, 2)
        # The list pane now opens much taller by default. This is an intentional
        # increase to the list area itself; no cards or page sections are moved.
        self.existing_splitter.setMinimumHeight(770)
        el.addWidget(self.existing_splitter, 1)
        self.existing_splitter.setSizes([560, 210])
        self.existing_splitter.handle(1).setCursor(Qt.CursorShape.SplitVCursor)
        # Keep individual assignment directly below the page header.
        root.insertWidget(2, existing_card)

        root.addStretch(1)

    def reload_profile(self, profile: dict):
        self.profile = profile
        while self.maps_layout.count():
            item = self.maps_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.map_checks = []
        maps = profile.get("texture_maps", [])
        for index, mapping in enumerate(maps):
            check = QCheckBox(f"{mapping['name']}   {mapping['suffix']}")
            check.setChecked(bool(mapping.get("enabled", True)))
            check.stateChanged.connect(self.update_preview)
            self.map_checks.append((mapping, check))
            self.maps_layout.addWidget(check, index // 2, index % 2)
        if not self.map_checks:
            self.maps_layout.addWidget(QLabel(t("No texture maps in this profile. Create a custom profile to add them.")), 0, 0, 1, 2)
        active_maps = self._active_texture_maps()
        by_name = {row.get("name"): row for row in active_maps}
        for key, mapping in list(self.existing_assignments.items()):
            if mapping:
                self.existing_assignments[key] = by_name.get(mapping.get("name"), active_maps[0] if active_maps else None)
        self.update_preview()
        self.rebuild_existing_preview()

    def retranslate(self):
        self.update_preview()
        self.rebuild_existing_preview()

    def update_preview(self, *_):
        selected = [mapping for mapping, check in self.map_checks if check.isChecked()]
        try:
            if not self.base_name.text().strip():
                self.preview_text.setPlainText(t("Enter a base name to preview texture filenames."))
                self.copy_all_button.setEnabled(False)
                return
            names = texture_names(self.base_name.text(), selected, self.extension.currentText(), self.settings.naming_options())
            # Asset names shown/copied in the UI never include the physical file extension.
            self.preview_text.setPlainText("\n".join(Path(filename).stem for _, filename in names))
            self.copy_all_button.setEnabled(bool(names))
        except ValueError as exc:
            self.preview_text.setPlainText(f"{t('Invalid input: ')}{exc}")
            self.copy_all_button.setEnabled(False)

    def copy_all(self):
        QApplication.clipboard().setText(self.preview_text.toPlainText())
        self.status_callback(t("Texture filename list copied."))

    def copy_selected(self):
        selected = self.preview_text.textCursor().selectedText()
        if selected:
            QApplication.clipboard().setText(selected)
            self.status_callback(t("Selected texture filename copied."))

    def choose_existing_files(self):
        filenames, _ = QFileDialog.getOpenFileNames(
            self, t("Select existing texture files"), "",
            t("Texture images (*.png *.jpg *.jpeg *.tif *.tiff *.tga *.dds *.bmp *.webp);;All files (*.*)"),
        )
        if filenames:
            known = {self._file_key(path) for path in self.existing_files}
            for filename in filenames:
                path = Path(filename)
                key = self._file_key(path)
                if path.is_file() and key not in known:
                    self.existing_files.append(path)
                    known.add(key)
                    maps = self._active_texture_maps()
                    self.existing_assignments[key] = maps[0] if maps else None
            self.rebuild_existing_preview()

    def clear_existing_files(self):
        self.existing_files.clear()
        self.existing_assignments.clear()
        self.existing_names.clear()
        self.existing_prefixes.clear()
        self.existing_prefix_enabled.clear()
        self.rebuild_existing_preview()

    def _assignment_for(self, source: Path):
        return self.existing_assignments.get(self._file_key(source))

    def _set_assignment(self, source: Path, mapping: dict | None):
        self.existing_assignments[self._file_key(source)] = mapping
        self.rebuild_existing_preview(preferred_source=source)

    def _set_name_override(self, source: Path, name: str):
        key = self._file_key(source)
        if name.strip():
            self.existing_names[key] = name.strip()
        else:
            self.existing_names.pop(key, None)
        self.rebuild_existing_preview(preferred_source=source)

    def _default_texture_prefix(self) -> str:
        """Return the active profile's suggested Textures category prefix."""
        categories = self.profile.get("categories", [])
        for category in categories:
            name = str(category.get("name", "")).strip().casefold()
            if name in {"texture", "textures"}:
                return str(category.get("prefix", "")).strip()
        return ""

    def _prefix_checkbox_checked(self, source: Path) -> bool:
        key = self._file_key(source)
        if key in self.existing_prefix_enabled:
            return self.existing_prefix_enabled[key]
        default_prefix = self._default_texture_prefix()
        return bool(default_prefix and source.stem.casefold().startswith(default_prefix.casefold()))

    def _prefix_override_for(self, source: Path) -> str | None:
        """Return None for untouched rows, empty to remove, or a prefix to apply."""
        key = self._file_key(source)
        if key not in self.existing_prefix_enabled:
            return None
        if not self.existing_prefix_enabled[key]:
            return ""
        return self.existing_prefixes.get(key) or self._default_texture_prefix()

    def _set_prefix_enabled(self, source: Path, enabled: bool) -> None:
        key = self._file_key(source)
        if enabled:
            prefix = self.existing_prefixes.get(key, "").strip() or self._default_texture_prefix()
            if not prefix:
                self.existing_prefix_enabled[key] = False
                self.status_callback(t("No texture prefix is configured in the active profile."))
            else:
                self.existing_prefixes[key] = prefix
                self.existing_prefix_enabled[key] = True
        else:
            # Keep the chosen prefix so checking the box again restores it.
            self.existing_prefixes.setdefault(key, self._default_texture_prefix())
            self.existing_prefix_enabled[key] = False
        self.rebuild_existing_preview(preferred_source=source)

    def _on_name_range_start_changed(self, value: int) -> None:
        if value > self.apply_name_to.value():
            self.apply_name_to.setValue(value)

    def _on_name_range_end_changed(self, value: int) -> None:
        if value < self.apply_name_from.value():
            self.apply_name_from.setValue(value)

    def _sync_name_range_limits(self, item_count: int) -> None:
        maximum = max(1, item_count)
        start = min(self.apply_name_from.value(), maximum)
        end = min(self.apply_name_to.value(), maximum)
        if start > end:
            start = end
        for spin, value in ((self.apply_name_from, start), (self.apply_name_to, end)):
            previous = spin.blockSignals(True)
            spin.setRange(1, maximum)
            spin.setValue(value)
            spin.blockSignals(previous)
        self.apply_name_button.setEnabled(item_count > 0)

    def apply_name_to_rows(self):
        name = self.apply_name_edit.text().strip()
        if not name or not self.existing_files:
            return
        rows = inclusive_row_indices(
            self.apply_name_from.value(), self.apply_name_to.value(), len(self.existing_files)
        )
        for row in rows:
            source = self.existing_files[row]
            self.existing_names[self._file_key(source)] = name
        self.rebuild_existing_preview()

    def _selected_texture_rows(self) -> list[int]:
        # Prefer the exact selection resolved by the custom mouse handler.
        # The live Qt selection can change when currentCell/editor focus moves.
        snapshot = self.existing_table.last_right_click_selected_rows
        if snapshot is not None:
            return [
                row for row in snapshot
                if 0 <= row < len(self.existing_files)
            ]
        return sorted({
            index.row()
            for index in self.existing_table.selectionModel().selectedRows()
        })

    def _show_texture_context_menu(self, clicked_row: int, position: QPoint) -> None:
        rows = self._selected_texture_rows()
        if not rows:
            self.existing_table.last_right_click_selected_rows = None
            return
        menu = QMenu(self)

        prefix_menu = menu.addMenu(t("Prefix"))
        prefix_menu.addAction(
            t("No prefix"), lambda checked=False: self._apply_prefix_to_rows("", rows)
        )
        categories = [
            category for category in self.profile.get("categories", [])
            if str(category.get("prefix", "")).strip()
        ]
        if categories:
            prefix_menu.addSeparator()
        for category in categories:
            category_name = str(category.get("name", "Asset"))
            prefix = str(category.get("prefix", "")).strip()
            prefix_menu.addAction(
                f"{category_name}  ({prefix})",
                lambda checked=False, value=prefix: self._apply_prefix_to_rows(value, rows),
            )

        map_menu = menu.addMenu(t("Map"))
        map_menu.addAction(t("No map"), lambda checked=False: self._apply_map_to_rows(None, rows))
        maps = self._active_texture_maps()
        if maps:
            map_menu.addSeparator()
        for mapping in maps:
            token_parts = [str(mapping.get("prefix", "")).strip(), str(mapping.get("suffix", "")).strip()]
            token = "".join(token_parts)
            label = f"{mapping.get('name', 'Texture map')}  ({token})" if token else str(mapping.get("name", "Texture map"))
            mapping_copy = dict(mapping)
            map_menu.addAction(
                label,
                lambda checked=False, value=mapping_copy: self._apply_map_to_rows(value, rows),
            )

        try:
            menu.exec(self.existing_table.viewport().mapToGlobal(position))
        finally:
            self.existing_table.last_right_click_selected_rows = None

    def _selection_keys_for_rows(self, rows: list[int]) -> set[str]:
        """Capture selected file identities before a table rebuild."""
        return {
            self._file_key(self.existing_files[row])
            for row in rows
            if 0 <= row < len(self.existing_files)
        }

    def _apply_prefix_to_rows(self, prefix: str, rows: list[int]) -> None:
        preserved_selection = self._selection_keys_for_rows(rows)
        for row in rows:
            if 0 <= row < len(self.existing_files):
                key = self._file_key(self.existing_files[row])
                # Empty string is an explicit "remove category prefix" override.
                self.existing_prefixes[key] = prefix
                self.existing_prefix_enabled[key] = bool(prefix)
        self.rebuild_existing_preview(preserve_selection_keys=preserved_selection)
        self.status_callback(f"{t('Prefix applied to selected textures: ')}{prefix or t('No prefix')}")

    def _apply_map_to_rows(self, mapping: dict | None, rows: list[int]) -> None:
        preserved_selection = self._selection_keys_for_rows(rows)
        for row in rows:
            if 0 <= row < len(self.existing_files):
                key = self._file_key(self.existing_files[row])
                self.existing_assignments[key] = dict(mapping) if mapping else None
        self.rebuild_existing_preview(preserve_selection_keys=preserved_selection)
        self.status_callback(
            f"{t('Map applied to selected textures: ')}{mapping.get('name') if mapping else t('No map')}"
        )

    def _on_existing_current_cell_changed(
        self, current_row: int, current_col: int, previous_row: int, previous_col: int
    ) -> None:
        if not self._rebuilding_existing and not self.existing_table._handling_right_click and current_row >= 0:
            self.existing_table.selection_anchor_row = current_row
        self._update_texture_image_preview(current_row, current_col, previous_row, previous_col)

    def rebuild_existing_preview(
        self, *_, preferred_source: Path | None = None,
        preserve_selection_keys: set[str] | None = None,
    ):
        if not hasattr(self, "existing_table"):
            return
        previous_row = self.existing_table.currentRow()
        selected_keys = (
            set(preserve_selection_keys)
            if preserve_selection_keys is not None
            else {
                self._file_key(self.existing_files[index.row()])
                for index in self.existing_table.selectionModel().selectedRows()
                if 0 <= index.row() < len(self.existing_files)
            }
        )
        anchor_key = (
            self._file_key(self.existing_files[self.existing_table.selection_anchor_row])
            if 0 <= self.existing_table.selection_anchor_row < len(self.existing_files) else None
        )
        if preferred_source is None and 0 <= previous_row < len(self.existing_files):
            preferred_source = self.existing_files[previous_row]
        preferred_key = self._file_key(preferred_source) if preferred_source is not None else None
        self._rebuilding_existing = True
        mappings = self._active_texture_maps()
        self.existing_count.setText(f"{len(self.existing_files)}{t(' files selected')}")
        self._sync_name_range_limits(len(self.existing_files))
        self.existing_preview = []
        self.existing_table.setRowCount(0)

        pairs: list[tuple[Path, Path]] = []
        overrides: dict[int, tuple[str, str]] = {}
        for row, source in enumerate(self.existing_files):
            mapping = self._assignment_for(source)
            if not mapping:
                pairs.append((source, source))
                overrides[row] = ("NO MAP", "Choose a map suffix for this texture.")
                continue
            try:
                target = build_texture_name(
                    source, mapping, mappings, self.settings.naming_options(),
                    self.existing_names.get(self._file_key(source)),
                    self._prefix_override_for(source),
                    [row.get("prefix", "") for row in self.profile.get("categories", [])],
                )
                pairs.append((source, target))
            except (ValueError, OSError) as exc:
                pairs.append((source, source))
                overrides[row] = ("INVALID", str(exc))

        # Preview the complete list in one call, so duplicate target names and
        # rename cycles are detected across all selected texture files.
        raw_previews = self.renamer.preview(pairs) if pairs else []
        for row, preview in enumerate(raw_previews):
            override = overrides.get(row)
            if override and preview.status != "MISSING":
                preview = type(preview)(preview.source, preview.target, override[0], override[1])
            self.existing_preview.append(preview)
            source = self.existing_files[row]
            mapping = self._assignment_for(source)
            self.existing_table.insertRow(row)
            self.existing_table.setRowHeight(row, 46)
            current_asset = QTableWidgetItem(source.stem)
            current_asset.setToolTip(source.name)
            self.existing_table.setItem(row, 0, current_asset)

            selector = QComboBox()
            selector.setMinimumHeight(36)
            selector.addItem(t("— No map —"), None)
            selected_index = 0
            for index, option in enumerate(mappings, start=1):
                prefix_token = str(option.get("prefix", "")).strip()
                suffix_token = str(option.get("suffix", "")).strip()
                token = (
                    f"{prefix_token} … {suffix_token}" if prefix_token and suffix_token
                    else prefix_token or suffix_token
                )
                label = f"{option['name']} · {token}" if token else option["name"]
                selector.addItem(label, option)
                if mapping and option.get("name") == mapping.get("name"):
                    selected_index = index
            selector.blockSignals(True)
            selector.setCurrentIndex(selected_index)
            selector.blockSignals(False)
            selector.currentIndexChanged.connect(
                lambda _idx, path=source, combo=selector: self._set_assignment(path, combo.currentData())
                if not self._rebuilding_existing else None
            )
            selector.installEventFilter(self.existing_table)
            self.existing_table.setCellWidget(row, 2, selector)

            key = self._file_key(source)
            displayed_prefix = self.existing_prefixes.get(key, "").strip() or self._default_texture_prefix()
            prefix_toggle = QCheckBox(displayed_prefix or "—")
            prefix_toggle.setMinimumHeight(34)
            prefix_toggle.setChecked(self._prefix_checkbox_checked(source))
            prefix_toggle.setToolTip(t(
                "Enable or disable the displayed category prefix for this texture."
            ))
            prefix_toggle.installEventFilter(self.existing_table)
            prefix_toggle.pressed.connect(
                lambda target_row=row: self.existing_table.setCurrentCell(target_row, 0)
            )
            prefix_toggle.toggled.connect(
                lambda checked, path=source: self._set_prefix_enabled(path, checked)
                if not self._rebuilding_existing else None
            )
            self.existing_table.setCellWidget(row, 1, prefix_toggle)

            name_editor = QLineEdit(self.existing_names.get(key, ""))
            name_editor.setMinimumHeight(34)
            name_editor.setPlaceholderText(source.stem)
            name_editor.editingFinished.connect(
                lambda path=source, editor=name_editor: self._set_name_override(path, editor.text())
                if not self._rebuilding_existing else None
            )
            name_editor.installEventFilter(self.existing_table)
            self.existing_table.setCellWidget(row, 3, name_editor)
            new_asset = QTableWidgetItem(preview.target.stem)
            new_asset.setToolTip(preview.target.name)
            self.existing_table.setItem(row, 4, new_asset)
            self.existing_table.setItem(row, 5, QTableWidgetItem(t(preview.status)))

        self._rebuilding_existing = False
        style_combo_popups(self.existing_table)
        ready = sum(item.status in {"READY", "UNCHANGED"} and self._assignment_for(item.source) is not None for item in self.existing_preview)
        blocked = sum(item.status not in {"READY", "UNCHANGED"} for item in self.existing_preview)
        self.apply_existing_button.setEnabled(bool(self.existing_preview) and ready > 0 and blocked == 0)
        if self.existing_files:
            file_keys = [self._file_key(path) for path in self.existing_files]
            restore_row = resolve_selected_row_index(file_keys, preferred_key, previous_row)
            was_blocked = self.existing_table.blockSignals(True)
            self.existing_table.setCurrentCell(restore_row, 0)
            selection = QItemSelection()
            restored_rows = [index for index, key in enumerate(file_keys) if key in selected_keys]
            for row in restored_rows:
                selection.select(
                    self.existing_table.model().index(row, 0),
                    self.existing_table.model().index(row, self.existing_table.columnCount() - 1),
                )
            if restored_rows:
                self.existing_table.selectionModel().select(
                    selection,
                    QItemSelectionModel.SelectionFlag.ClearAndSelect
                    | QItemSelectionModel.SelectionFlag.Rows,
                )
            self.existing_table.blockSignals(was_blocked)
            self.existing_table.selection_anchor_row = (
                file_keys.index(anchor_key) if anchor_key in file_keys else restore_row
            )
            self._update_texture_image_preview(restore_row, 0, previous_row, -1)
        else:
            self.image_preview.setPixmap(QPixmap())
            self.image_preview.setText(t("Select a texture row to preview its image."))
            self.image_info.setText("—")

    def _update_texture_image_preview(self, current_row: int, _current_col: int, _previous_row: int, _previous_col: int):
        if current_row < 0 or current_row >= len(self.existing_files):
            return
        source = self.existing_files[current_row]
        reader = QImageReader(str(source))
        original_size = reader.size()
        if original_size.isValid():
            scaled_size = QSize(original_size)
            available = self.image_preview.contentsRect().size()
            preview_width = max(100, min(250, available.width()))
            preview_height = max(70, min(180, available.height()))
            scaled_size.scale(
                preview_width, preview_height,
                Qt.AspectRatioMode.KeepAspectRatio,
            )
            reader.setScaledSize(scaled_size)
        pixmap = QPixmap.fromImage(reader.read())
        if pixmap.isNull():
            self.image_preview.setPixmap(QPixmap())
            self.image_preview.setText(t("Preview unavailable for this image format."))
        else:
            self.image_preview.setText("")
            available = self.image_preview.contentsRect().size()
            self.image_preview.setPixmap(pixmap.scaled(
                max(100, min(250, available.width())),
                max(70, min(180, available.height())),
                Qt_KeepAspectRatio, Qt_SmoothTransformation,
            ))
        try:
            size = source.stat().st_size
            dimensions = f"{original_size.width()} × {original_size.height()}" if original_size.isValid() else "—"
            self.image_info.setText(f"{source.name}\n{dimensions} px · {source.suffix.upper()} · {size / 1024:.1f} KB")
        except OSError:
            self.image_info.setText(source.name)

    def apply_existing_suffix(self):
        if not self.existing_preview:
            return
        ready = sum(item.status == "READY" for item in self.existing_preview)
        if ready == 0:
            return
        delete_sources = self.delete_originals_check.isChecked()
        if self.settings.values.get("confirm_before_rename", True):
            action_text = (
                t("The source files will be renamed in place.")
                if delete_sources else t("New renamed copies will be created; source files will be kept.")
            )
            answer = QMessageBox.question(
                self, t("Confirm texture rename"),
                f"{t('Apply individually assigned suffixes to ')}{ready} {t('file(s)?')}\n\n{action_text}",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        selected_row = self.existing_table.currentRow()
        selected_source = self.existing_files[selected_row] if 0 <= selected_row < len(self.existing_files) else None
        try:
            operation = (
                self.renamer.apply(self.existing_preview, write_log=bool(self.settings.values["write_operation_log"]))
                if delete_sources else
                self.renamer.copy(self.existing_preview, write_log=bool(self.settings.values["write_operation_log"]))
            )
            changed = {str(Path(entry["source"]).resolve()).casefold(): Path(entry["target"]) for entry in operation["entries"]}
            preferred_after_rename = (
                changed.get(self._file_key(selected_source), selected_source)
                if selected_source is not None else None
            )
            previous_files = list(self.existing_files)
            self.existing_files = [changed.get(self._file_key(path), path) for path in previous_files]
            old_names = dict(self.existing_names)
            old_prefixes = dict(self.existing_prefixes)
            old_prefix_enabled = dict(self.existing_prefix_enabled)
            self.existing_assignments = {
                self._file_key(new_path): self.existing_assignments.get(self._file_key(old_path))
                for old_path, new_path in zip(previous_files, self.existing_files)
            }
            self.existing_names = {
                self._file_key(new_path): old_names.get(self._file_key(old_path), "")
                for old_path, new_path in zip(previous_files, self.existing_files)
                if old_names.get(self._file_key(old_path), "")
            }
            self.existing_prefixes = {
                self._file_key(new_path): old_prefixes.get(self._file_key(old_path), "")
                for old_path, new_path in zip(previous_files, self.existing_files)
                if self._file_key(old_path) in old_prefixes
            }
            self.existing_prefix_enabled = {
                self._file_key(new_path): old_prefix_enabled.get(self._file_key(old_path), False)
                for old_path, new_path in zip(previous_files, self.existing_files)
                if self._file_key(old_path) in old_prefix_enabled
            }
            if delete_sources:
                self.status_callback(f"{t('Texture rename complete: ')}{ready} {t('file(s).')}")
                message = f"{t('Renamed ')}{ready} {t('texture file(s). You can undo the last operation from Assets.')}"
            else:
                self.status_callback(f"{t('Texture copies created: ')}{ready} {t('file(s).')}")
                message = f"{t('Created ')}{ready} {t('renamed texture copies. Original files were preserved. You can undo the copies from Assets.')}"
            QMessageBox.information(self, t("Texture rename complete"), message)
            self.rebuild_existing_preview(preferred_source=preferred_after_rename)
        except (RenameError, OSError) as exc:
            QMessageBox.critical(self, t("Texture rename failed"), t(str(exc)))
            self.rebuild_existing_preview()



Qt_AlignCenter = Qt.AlignmentFlag.AlignCenter
Qt_AlignLeft = Qt.AlignmentFlag.AlignLeft
Qt_KeepAspectRatio = Qt.AspectRatioMode.KeepAspectRatio
Qt_SmoothTransformation = Qt.TransformationMode.SmoothTransformation
