from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QComboBox,
    QCheckBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from chernozem_forge.services.i18n import current_language, t
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.services.texture_converter import TextureConverter, TextureConversionError
from chernozem_forge.services.texture_workflow_converter import TextureWorkflowConverter, TextureWorkflowError
from chernozem_forge.styles.industrial_style import style_combo_popups
from chernozem_forge.ui.common import action_button, card, eyebrow, subtle, title


def supported_image_filter() -> str:
    """Return the file-dialog filter in the currently selected UI language."""
    return t("Supported images (*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.webp *.tga);;All files (*.*)")


class MapConversionPage(QWidget):
    """Dedicated workspace for file formats, PBR workflows and documentation."""

    def __init__(self, settings: SettingsStore, status_callback, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.status_callback = status_callback
        self.converter = TextureConverter()
        self.workflow_converter = TextureWorkflowConverter()
        self.conversion_files: list[Path] = []
        self.conversion_preview = []
        self.profile: dict = {}
        self._build_ui()
        self.reload_profile({"name": settings.values.get("active_profile", "CRYENGINE")})
        style_combo_popups(self)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(14)
        header = QHBoxLayout()
        title_stack = QVBoxLayout()
        title_stack.setSpacing(5)
        title_stack.addWidget(title("Map Conversion"))
        title_stack.addWidget(subtle("Convert texture formats and transform PBR map workflows without overwriting sources."))
        header.addLayout(title_stack, 1)
        root.addLayout(header)

        self.profile_label = subtle("")
        root.addWidget(self.profile_label)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("MapConversionTabs")
        self._build_format_tab()
        self._build_workflows_tab()
        self._build_documentation_tab()
        root.addWidget(self.tabs, 1)

    def _build_format_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(12)

        convert_card, card_layout = card()
        card_layout.addWidget(eyebrow("TEXTURE FORMAT CONVERTER"))
        card_layout.addWidget(subtle(
            "Convert image files to another format. Source handling is controlled by the delete-source option; existing outputs are never overwritten."
        ))
        controls = QHBoxLayout()
        self.choose_conversion_button = action_button("Choose images…")
        self.choose_conversion_button.clicked.connect(self.choose_conversion_files)
        self.clear_conversion_button = action_button("Clear", quiet=True)
        self.clear_conversion_button.clicked.connect(self.clear_conversion_files)
        controls.addWidget(self.choose_conversion_button)
        controls.addWidget(self.clear_conversion_button)
        controls.addSpacing(16)
        controls.addWidget(QLabel("Output format"))
        self.output_format = QComboBox()
        for fmt, suffix in (
            ("TIFF", ".tif"), ("PNG", ".png"), ("JPEG", ".jpg"),
            ("BMP", ".bmp"), ("WEBP", ".webp"), ("TGA", ".tga"),
        ):
            self.output_format.addItem(f"{fmt} ({suffix})", fmt)
        self.output_format.currentIndexChanged.connect(self.rebuild_conversion_preview)
        controls.addWidget(self.output_format)
        self.delete_conversion_sources_check = QCheckBox(t("Delete source files"))
        self.delete_conversion_sources_check.setChecked(False)
        self.delete_conversion_sources_check.setToolTip(t(
            "After every converted output is created successfully, delete the original source files."
        ))
        controls.addStretch(1)
        card_layout.addLayout(controls)
        card_layout.addWidget(self.delete_conversion_sources_check)

        self.conversion_table = QTableWidget(0, 3)
        self.conversion_table.setHorizontalHeaderLabels(["SOURCE IMAGE", "OUTPUT IMAGE", "STATUS"])
        self.conversion_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.conversion_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.conversion_table.setAlternatingRowColors(True)
        self.conversion_table.horizontalHeader().setStretchLastSection(True)
        self.conversion_table.setColumnWidth(0, 270)
        self.conversion_table.setColumnWidth(1, 270)
        self.conversion_table.setMinimumHeight(270)
        card_layout.addWidget(self.conversion_table)

        self.convert_button = action_button("Convert selected images", primary=True)
        self.convert_button.clicked.connect(self.convert_images)
        self.convert_button.setEnabled(False)
        card_layout.addWidget(self.convert_button)
        layout.addWidget(convert_card)
        layout.addStretch(1)
        self.tabs.addTab(tab, t("File format"))

    def _build_workflows_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(12)

        workflow_card, card_layout = card()
        card_layout.addWidget(eyebrow("PBR / NORMAL / CHANNEL WORKFLOWS"))
        card_layout.addWidget(subtle(
            "Choose an operation. The form shows only the maps and settings required by that operation."
        ))
        self.workflow_operation = self._new_combo()
        self.workflow_operation.addItem("Roughness → Specular / Glossiness", "roughness_to_specular_glossiness")
        self.workflow_operation.addItem("Metallic + Base Color + Roughness → Specular / Glossiness", "metallic_roughness_to_specular_glossiness")
        self.workflow_operation.addItem("Specular / Glossiness → Metallic / Roughness (approx.)", "specular_glossiness_to_metallic_roughness")
        self.workflow_operation.addItem("Normal Map · DirectX ↔ OpenGL", "normal_convention")
        self.workflow_operation.addItem("Pack Detail / Mask Channels (RGBA)", "pack_channels")
        self.workflow_operation.addItem(
            t("Albedo (RGB) + Alpha Mask → RGBA"), "albedo_alpha"
        )
        self.workflow_operation.addItem(
            t("Normal Map (RGB) + Gloss (Alpha) → CRYENGINE DDNA"), "normal_gloss_to_ddna"
        )
        self.workflow_operation.currentIndexChanged.connect(self._workflow_operation_changed)
        form = QFormLayout()
        form.addRow("Operation", self.workflow_operation)

        self.workflow_source_edit = self._workflow_path_edit("Select source image")
        self.workflow_base_edit = self._workflow_path_edit("Select Base Color / Albedo")
        self.workflow_metallic_edit = self._workflow_path_edit("Select Metallic map")
        self.workflow_roughness_edit = self._workflow_path_edit("Select Roughness map")
        self.workflow_source_label = QLabel("Source map")
        self.workflow_base_label = QLabel("Base Color / Albedo")
        self.workflow_metallic_label = QLabel("Metallic map")
        self.workflow_roughness_label = QLabel("Roughness map")
        self.workflow_alpha_edit = self._workflow_path_edit("Select grayscale alpha / opacity mask")
        self.workflow_alpha_label = QLabel(t("Alpha mask"))
        self.workflow_alpha_preset = QComboBox()
        for preset in ("AlbedoWithOpacity", "AlbedoWithCoverage", "AlbedoWithGenericAlpha"):
            self.workflow_alpha_preset.addItem(preset, preset)
        self.workflow_alpha_preset_label = QLabel(t("CryTIF alpha preset"))
        self.workflow_gloss_edit = self._workflow_path_edit("Select grayscale gloss map")
        self.workflow_gloss_label = QLabel(t("Gloss map (Alpha)"))
        for label, field in (
            (self.workflow_source_label, self.workflow_source_edit),
            (self.workflow_base_label, self.workflow_base_edit),
            (self.workflow_metallic_label, self.workflow_metallic_edit),
            (self.workflow_roughness_label, self.workflow_roughness_edit),
            (self.workflow_alpha_label, self.workflow_alpha_edit),
            (self.workflow_gloss_label, self.workflow_gloss_edit),
        ):
            form.addRow(label, field)
        form.addRow(self.workflow_alpha_preset_label, self.workflow_alpha_preset)

        self.workflow_source_convention = QComboBox()
        self.workflow_source_convention.addItems(["DirectX", "OpenGL"])
        self.workflow_target_convention = QComboBox()
        self.workflow_target_convention.addItems(["DirectX", "OpenGL"])
        self.workflow_source_convention_label = QLabel("Source normal convention")
        self.workflow_target_convention_label = QLabel("Target normal convention")
        form.addRow(self.workflow_source_convention_label, self.workflow_source_convention)
        form.addRow(self.workflow_target_convention_label, self.workflow_target_convention)

        self.workflow_channel_edits = {}
        self.workflow_channel_labels = {}
        for channel in ("R", "G", "B", "A"):
            edit = self._workflow_path_edit(f"Optional {channel} channel image")
            label = QLabel(f"{channel} channel")
            self.workflow_channel_edits[channel] = edit
            self.workflow_channel_labels[channel] = label
            form.addRow(label, edit)

        self.workflow_output_edit = self._workflow_path_edit("Optional output PNG path", save=True)
        self.workflow_output_label = QLabel(t("Output PNG (optional)"))
        form.addRow(self.workflow_output_label, self.workflow_output_edit)
        card_layout.addLayout(form)
        self.workflow_info_label = subtle("")
        card_layout.addWidget(self.workflow_info_label)
        self.workflow_preview_label = QLabel(t("Generated output preview will appear here."))
        self.workflow_preview_label.setObjectName("TexturePreview")
        self.workflow_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.workflow_preview_label.setMinimumHeight(180)
        self.workflow_preview_label.setMaximumHeight(210)
        self.workflow_preview_label.setWordWrap(True)
        self.workflow_preview_label.setVisible(False)
        card_layout.addWidget(self.workflow_preview_label)
        self.workflow_preview_path_label = subtle("")
        self.workflow_preview_path_label.setVisible(False)
        card_layout.addWidget(self.workflow_preview_path_label)
        self.workflow_run_button = action_button("Run map conversion", primary=True)
        self.workflow_run_button.clicked.connect(self.run_workflow_conversion)
        card_layout.addWidget(self.workflow_run_button)
        layout.addWidget(workflow_card)
        layout.addStretch(1)
        self.tabs.addTab(tab, t("Map workflows"))
        self._workflow_operation_changed()

    def _build_documentation_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(10, 12, 10, 10)
        self.documentation = QTextBrowser()
        self.documentation.setObjectName("MapConversionDocumentation")
        self.documentation.setOpenExternalLinks(False)
        self.documentation.setReadOnly(True)
        self.documentation.setMinimumHeight(420)
        layout.addWidget(self.documentation)
        self.tabs.addTab(tab, t("Documentation"))
        self._load_documentation()

    def _is_cryengine_profile(self) -> bool:
        target = str(self.profile.get("engine_target", self.profile.get("name", "")))
        return "cryengine" in target.casefold()

    @staticmethod
    def _new_combo() -> QComboBox:
        return QComboBox()

    @staticmethod
    def _workflow_path_edit(placeholder: str, save: bool = False) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        button = action_button("Save as…" if save else "Browse…")
        button.clicked.connect(lambda: MapConversionPage._choose_workflow_path(edit, save=save))
        row.addWidget(edit, 1)
        row.addWidget(button)
        container.path_edit = edit
        return container

    @staticmethod
    def _choose_workflow_path(edit: QLineEdit, save: bool = False) -> None:
        if save:
            filename, _ = QFileDialog.getSaveFileName(
                None, t("Choose output image"), edit.text().strip() or "packed.png", t("PNG image (*.png)")
            )
        else:
            filename, _ = QFileDialog.getOpenFileName(
                None, t("Select texture image"), "", supported_image_filter()
            )
        if filename:
            edit.setText(filename)

    def _load_documentation(self) -> None:
        docs_dir = Path(__file__).resolve().parents[2] / "resources" / "docs"
        language = current_language()
        doc_name = "map_conversion_ru.md" if language == "ru" else "map_conversion_en.md"
        path = docs_dir / doc_name
        try:
            self.documentation.setMarkdown(path.read_text(encoding="utf-8"))
        except OSError:
            self.documentation.setPlainText(t("Map Conversion documentation is missing."))

    def _workflow_operation_changed(self, *_):
        if not hasattr(self, "workflow_operation"):
            return
        operation = self.workflow_operation.currentData()
        self.workflow_preview_label.clear()
        self.workflow_preview_label.setVisible(False)
        self.workflow_preview_path_label.clear()
        self.workflow_preview_path_label.setVisible(False)
        visibility = {
            "roughness_to_specular_glossiness": {"roughness", "base", "metallic"},
            "metallic_roughness_to_specular_glossiness": {"roughness", "base", "metallic"},
            "specular_glossiness_to_metallic_roughness": {"source", "base"},
            "normal_convention": {"source", "convention"},
            "pack_channels": {"channels", "output"},
            "albedo_alpha": {"base", "alpha", "alpha_preset", "output"},
            "normal_gloss_to_ddna": {"source", "gloss", "output"},
        }.get(operation, {"source", "base", "metallic", "roughness"})

        self.workflow_source_label.setText(
            t("Normal Map (RGB)") if operation == "normal_gloss_to_ddna" else t("Source map")
        )
        self.workflow_base_label.setText(
            t("Albedo / Diffuse (RGB)") if operation == "albedo_alpha" else t("Base Color / Albedo")
        )
        for label, field, key in (
            (self.workflow_source_label, self.workflow_source_edit, "source"),
            (self.workflow_base_label, self.workflow_base_edit, "base"),
            (self.workflow_metallic_label, self.workflow_metallic_edit, "metallic"),
            (self.workflow_roughness_label, self.workflow_roughness_edit, "roughness"),
            (self.workflow_alpha_label, self.workflow_alpha_edit, "alpha"),
            (self.workflow_gloss_label, self.workflow_gloss_edit, "gloss"),
            (self.workflow_source_convention_label, self.workflow_source_convention, "convention"),
            (self.workflow_target_convention_label, self.workflow_target_convention, "convention"),
        ):
            label.setVisible(key in visibility)
            field.setVisible(key in visibility)

        for channel in ("R", "G", "B", "A"):
            self.workflow_channel_labels[channel].setVisible("channels" in visibility)
            self.workflow_channel_edits[channel].setVisible("channels" in visibility)
        show_cryengine_preset = (
            operation == "albedo_alpha" and self._is_cryengine_profile()
        )
        self.workflow_alpha_preset_label.setVisible(show_cryengine_preset)
        self.workflow_alpha_preset.setVisible(show_cryengine_preset)
        self.workflow_output_label.setVisible("output" in visibility)
        self.workflow_output_edit.setVisible("output" in visibility)

        hints = {
            "roughness_to_specular_glossiness": "Roughness is inverted into the output alpha (Glossiness). Without Base Color and Metallic maps, specular RGB uses dielectric F0 = 0.04.",
            "metallic_roughness_to_specular_glossiness": "Uses F0 = lerp(0.04, Base Color, Metallic); alpha stores 1 − Roughness.",
            "specular_glossiness_to_metallic_roughness": "Approximate reverse: requires Base Color. Metallic is estimated from F0 = 0.04; always inspect the result.",
            "normal_convention": "Converts tangent-space convention by inverting the green (Y) channel when DirectX and OpenGL differ.",
            "pack_channels": "Packs selected grayscale maps into RGBA. Missing RGB channels become black; missing Alpha becomes white.",
            "albedo_alpha": "Copies Albedo / Diffuse into RGB and the grayscale alpha mask into A. The result is a generic RGBA PNG; target-engine import settings determine how Alpha is interpreted.",
            "normal_gloss_to_ddna": "CRYENGINE-specific packing: Normal Map RGB + Glossiness Alpha, saved as a DDNA-style PNG. Compile/import it with the target CRYENGINE toolchain.",
        }
        hint = t(hints.get(operation, "Choose a map workflow."))
        if (
            operation == "albedo_alpha" and self._is_cryengine_profile()
        ):
            hint += " " + t("For CRYENGINE, choose the CryTIF alpha preset separately during texture compilation.")
        self.workflow_info_label.setText(hint)

    def run_workflow_conversion(self) -> None:
        operation = self.workflow_operation.currentData()

        def path_from(edit, required: bool = False):
            value = edit.path_edit.text().strip()
            if not value:
                if required:
                    raise TextureWorkflowError("Choose all required source images before converting.")
                return None
            path = Path(value)
            if not path.is_file():
                raise TextureWorkflowError(f"Source file does not exist: {path}")
            return path

        try:
            if operation in {"roughness_to_specular_glossiness", "metallic_roughness_to_specular_glossiness"}:
                roughness = path_from(self.workflow_roughness_edit, required=True)
                needs_metallic_inputs = operation == "metallic_roughness_to_specular_glossiness"
                base = path_from(self.workflow_base_edit, required=needs_metallic_inputs)
                metallic = path_from(self.workflow_metallic_edit, required=needs_metallic_inputs)
                result = self.workflow_converter.roughness_to_specular_glossiness(roughness, base, metallic)
            elif operation == "specular_glossiness_to_metallic_roughness":
                source = path_from(self.workflow_source_edit, required=True)
                base = path_from(self.workflow_base_edit, required=True)
                result = self.workflow_converter.specular_glossiness_to_metallic_roughness(source, base)
            elif operation == "normal_convention":
                source = path_from(self.workflow_source_edit, required=True)
                result = self.workflow_converter.convert_normal_convention(
                    source, self.workflow_source_convention.currentText(), self.workflow_target_convention.currentText()
                )
            elif operation == "pack_channels":
                channels = {
                    channel: Path(edit.path_edit.text().strip()) if edit.path_edit.text().strip() else None
                    for channel, edit in self.workflow_channel_edits.items()
                }
                for channel_path in channels.values():
                    if channel_path and not channel_path.is_file():
                        raise TextureWorkflowError(f"Channel source does not exist: {channel_path}")
                output_text = self.workflow_output_edit.path_edit.text().strip()
                reference = next((candidate for candidate in channels.values() if candidate), None)
                if not output_text and reference is None:
                    raise TextureWorkflowError("Choose at least one source channel.")
                output = Path(output_text) if output_text else reference.with_name(f"{reference.stem}_packed.png")
                result = self.workflow_converter.pack_channels(channels, output, reference)
            elif operation == "albedo_alpha":
                albedo = path_from(self.workflow_base_edit, required=True)
                alpha = path_from(self.workflow_alpha_edit, required=True)
                output_text = self.workflow_output_edit.path_edit.text().strip()
                output = Path(output_text) if output_text else None
                result = self.workflow_converter.combine_albedo_alpha(albedo, alpha, output)
            elif operation == "normal_gloss_to_ddna":
                normal = path_from(self.workflow_source_edit, required=True)
                gloss = path_from(self.workflow_gloss_edit, required=True)
                output_text = self.workflow_output_edit.path_edit.text().strip()
                output = Path(output_text) if output_text else None
                result = self.workflow_converter.normal_gloss_to_ddna(normal, gloss, output)
            else:
                raise TextureWorkflowError("Unknown conversion workflow.")

            targets = "\n".join(str(path) for path in result.created)
            if operation in {"albedo_alpha", "normal_gloss_to_ddna"} and result.created:
                preview = QPixmap(str(result.created[0]))
                if not preview.isNull():
                    preview = preview.scaled(
                        520, 190,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    self.workflow_preview_label.setPixmap(preview)
                    self.workflow_preview_label.setVisible(True)
                    self.workflow_preview_path_label.setText(str(result.created[0]))
                    self.workflow_preview_path_label.setVisible(True)
            note = f"\n\n{result.note}" if result.note else ""
            if (
                operation == "albedo_alpha" and self._is_cryengine_profile()
            ):
                note += (
                    f"\n\n{t('CryTIF preset to select during compilation: ')}"
                    f"{self.workflow_alpha_preset.currentData()}"
                    f"\n{t('This preset is not embedded in the PNG output.')}"
                )
            if result.approximate:
                note = "\n\nAPPROXIMATION — review the result before using it." + note
            self.status_callback(f"{t('Map conversion complete: ')}{len(result.created)}")
            QMessageBox.information(self, t("Map conversion complete"), f"{t('Created:')}\n{targets}{note}")
        except (TextureWorkflowError, OSError, ValueError) as exc:
            QMessageBox.warning(self, t("Map conversion failed"), t(str(exc)))

    def choose_conversion_files(self) -> None:
        filenames, _ = QFileDialog.getOpenFileNames(self, t("Select images to convert"), "", supported_image_filter())
        if filenames:
            known = {str(path.resolve()).casefold() for path in self.conversion_files}
            for filename in filenames:
                path = Path(filename)
                key = str(path.resolve()).casefold()
                if path.is_file() and key not in known:
                    self.conversion_files.append(path)
                    known.add(key)
            self.rebuild_conversion_preview()

    def clear_conversion_files(self) -> None:
        self.conversion_files.clear()
        self.rebuild_conversion_preview()

    def rebuild_conversion_preview(self, *_):
        fmt = self.output_format.currentData()
        try:
            self.conversion_preview = self.converter.preview(self.conversion_files, fmt) if fmt else []
        except ValueError:
            self.conversion_preview = []
        self.conversion_table.setRowCount(len(self.conversion_preview))
        ready = blocked = 0
        for row, item in enumerate(self.conversion_preview):
            for col, value in enumerate((str(item.source), item.target.name, t(item.status))):
                cell = QTableWidgetItem(value)
                cell.setToolTip(value)
                self.conversion_table.setItem(row, col, cell)
            if item.status == "READY":
                ready += 1
            else:
                blocked += 1
        self.convert_button.setEnabled(bool(self.conversion_preview) and ready > 0 and blocked == 0)

    def convert_images(self) -> None:
        if not self.conversion_preview:
            return
        ready = len(self.conversion_preview)
        fmt = self.output_format.currentData()
        delete_sources = self.delete_conversion_sources_check.isChecked()
        source_note = (
            t("Original source files will be deleted only after all converted outputs are verified.")
            if delete_sources else t("Original files will be preserved. Existing outputs will not be overwritten.")
        )
        if self.settings.values.get("confirm_before_rename", True):
            answer = QMessageBox.question(
                self, t("Confirm texture conversion"),
                f"{t('Create ')}{ready} {t('converted image copy/copies in format ')}{fmt}?\n\n{source_note}",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            result = self.converter.convert(self.conversion_preview, fmt)
            if delete_sources:
                # Verify every output before deleting any source file.
                missing_outputs = [item.target for item in result if not item.target.is_file()]
                same_paths = [item.source for item in result if item.source.resolve() == item.target.resolve(strict=False)]
                if missing_outputs or same_paths:
                    raise TextureConversionError(
                        "Source deletion was cancelled because one or more converted outputs could not be verified."
                    )
                deleted_sources = []
                deletion_errors = []
                for item in result:
                    try:
                        item.source.unlink()
                        deleted_sources.append(item.source)
                    except OSError as exc:
                        deletion_errors.append(f"{item.source}: {exc}")
                deleted_keys = {str(path.resolve()).casefold() for path in deleted_sources}
                self.conversion_files = [
                    path for path in self.conversion_files
                    if str(path.resolve()).casefold() not in deleted_keys
                ]
                if deletion_errors:
                    self.status_callback(f"{t('Texture conversion complete: ')}{len(result)}")
                    QMessageBox.warning(
                        self, t("Conversion complete with warnings"),
                        f"{t('Converted outputs were created, but some source files could not be deleted:')}\n"
                        + "\n".join(deletion_errors),
                    )
                else:
                    self.status_callback(f"{t('Texture conversion complete: ')}{len(result)}")
                    QMessageBox.information(
                        self, t("Conversion complete"),
                        f"{t('Created ')}{len(result)} {t('converted texture copies. Original source files were deleted.')}",
                    )
            else:
                self.status_callback(f"{t('Texture conversion complete: ')}{len(result)}")
                QMessageBox.information(
                    self, t("Conversion complete"),
                    f"{t('Created ')}{len(result)} {t('converted texture copies. Original files were preserved.')}",
                )
            self.rebuild_conversion_preview()
        except (TextureConversionError, OSError) as exc:
            QMessageBox.critical(self, t("Conversion failed"), t(str(exc)))
            self.rebuild_conversion_preview()

    def reload_profile(self, profile: dict) -> None:
        self.profile = profile
        is_cryengine = "cryengine" in str(profile.get("engine_target", profile.get("name", ""))).casefold()
        # Albedo + Alpha is a generic RGBA packing workflow. DDNA is specific
        # to CRYENGINE and is disabled for all other built-in profiles.
        for operation_id in ("normal_gloss_to_ddna",):
            operation_index = self.workflow_operation.findData(operation_id)
            if operation_index >= 0:
                model_item = self.workflow_operation.model().item(operation_index)
                if model_item is not None:
                    model_item.setEnabled(is_cryengine)
                if not is_cryengine and self.workflow_operation.currentData() == operation_id:
                    self.workflow_operation.setCurrentIndex(0)
        workflows = profile.get("texture_workflows", {})
        target_normal = workflows.get("normal_convention", "DirectX")
        target_index = self.workflow_target_convention.findText(target_normal)
        if target_index >= 0:
            self.workflow_target_convention.setCurrentIndex(target_index)
            self.workflow_source_convention.setCurrentIndex(1 - target_index)

        pbr_workflow = workflows.get("pbr_workflow", "Metallic-Roughness")
        preferred_operation = (
            "metallic_roughness_to_specular_glossiness"
            if pbr_workflow == "Specular-Glossiness"
            else "specular_glossiness_to_metallic_roughness"
        )
        preferred_index = self.workflow_operation.findData(preferred_operation)
        if preferred_index >= 0:
            self.workflow_operation.setCurrentIndex(preferred_index)

        self._update_profile_summary()
        self._workflow_operation_changed()

    def _update_profile_summary(self) -> None:
        profile = self.profile or {}
        workflows = profile.get("texture_workflows", {})
        target_normal = workflows.get("normal_convention", "DirectX")
        pbr_workflow = workflows.get("pbr_workflow", "Metallic-Roughness")
        packed_layout = workflows.get("packed_layout", "Separate")
        channel_labels = {
            "ORM": {"R": "R · Ambient Occlusion", "G": "G · Roughness", "B": "B · Metallic", "A": "A · Optional / Opacity"},
            "Metallic-Smoothness": {"R": "R · Metallic", "G": "G · Optional", "B": "B · Optional", "A": "A · Smoothness"},
            "Separate": {"R": "R · Detail / Mask", "G": "G · Detail / Mask", "B": "B · Detail / Mask", "A": "A · Detail / Mask"},
            "Custom": {"R": "R channel", "G": "G channel", "B": "B channel", "A": "A channel"},
        }.get(packed_layout, {})
        for channel, label in self.workflow_channel_labels.items():
            label.setText(t(channel_labels.get(channel, f"{channel} channel")))
        self.profile_label.setText(
            f"{t('Active profile: ')}{profile.get('name', '—')} · "
            f"{t('Normal convention: ')}{target_normal} · "
            f"{t('PBR workflow: ')}{pbr_workflow} · "
            f"{t('Packed layout: ')}{packed_layout}"
        )

    def retranslate(self) -> None:
        self._update_profile_summary()
        self._workflow_operation_changed()
        self._load_documentation()
