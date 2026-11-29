from pathlib import Path
import re
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src" / "chernozem_forge"


class UiLayoutContractTests(unittest.TestCase):
    def test_main_window_has_no_right_context_panel(self):
        source = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        self.assertNotIn("ContextPanel", source)
        self.assertNotIn("context_panel", source)
        self.assertIn("body.addWidget(self.stack, 1)", source)

    def test_top_bar_contains_only_branding_and_profile_controls(self):
        source = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        self.assertNotIn("language_combo", source)
        self.assertNotIn("settings_button", source)
        self.assertIn("self.profile_combo = QComboBox()", source)

    def test_settings_uses_the_shared_full_language_picker(self):
        source = (SRC / "ui" / "pages" / "settings_page.py").read_text(encoding="utf-8")
        self.assertIn("populate_language_combo", source)
        self.assertIn("self.language_combo", source)

    def test_name_generator_is_not_in_workspace_navigation(self):
        source = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        self.assertNotIn('("name_generator",', source)
        main = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        self.assertNotIn('add_page("name_generator"', main)

    def test_sidebar_has_no_numeric_navigation_prefixes(self):
        source = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        items_match = re.search(r"ITEMS\s*=\s*\[(.*?)\n\s*\]", source, re.S)
        self.assertIsNotNone(items_match)
        items_block = items_match.group(1)
        self.assertNotRegex(items_block, r'"0[1-6]"')
        self.assertIn("button = QPushButton(t(name))", source)

    def test_checkmark_style_handles_checkbox_and_table_indicators(self):
        source = (SRC / "styles" / "industrial_style.py").read_text(encoding="utf-8")
        self.assertIn("PE_IndicatorCheckBox", source)
        self.assertIn("PE_IndicatorItemViewItemCheck", source)
        self.assertIn("drawPath(path)", source)
        self.assertIn("NoBrush", source)

    def test_combo_popup_uses_a_single_antialiased_border_without_hard_region_mask(self):
        style = (SRC / "styles" / "industrial_style.py").read_text(encoding="utf-8")
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        arrow = SRC / "resources" / "branding" / "combo-chevron.png"
        self.assertTrue(arrow.is_file())
        self.assertIn('"combo-chevron.png"', style)
        self.assertIn("QComboBox::down-arrow", style)
        self.assertIn("image: url(", style)
        self.assertIn('combo.setProperty("forge_chevron_applied", True)', style)
        self.assertIn('popup.setObjectName("ForgeComboPopup")', style)
        self.assertIn('"#ForgeComboPopup {"', style)
        self.assertIn('" border: 1px solid #59674F; border-radius: 10px;"', style)
        self.assertIn("popup_layout.setContentsMargins(3, 3, 3, 3)", style)
        self.assertNotIn("RoundedPopupMask", style)
        self.assertNotIn("setMask(", style)
        self.assertIn("WA_TranslucentBackground, False", style)
        self.assertIn("NoDropShadowWindowHint", style)
        self.assertIn("view.viewport().setAutoFillBackground(False)", style)
        self.assertIn("QComboBox::drop-down", theme)
        self.assertNotIn("border-top: 6px solid #B8C39F", theme)
        self.assertIn("QComboBox QAbstractItemView::item:selected", theme)

    def test_through_row_spinbox_has_inset_spacing_and_transparent_chevrons(self):
        style = (SRC / "styles" / "industrial_style.py").read_text(encoding="utf-8")
        up_arrow = SRC / "resources" / "branding" / "spin-chevron-up.png"
        self.assertTrue(up_arrow.is_file())
        self.assertIn("QSpinBox::up-button", style)
        self.assertIn("QSpinBox::down-button", style)
        self.assertIn("QSpinBox::up-arrow", style)
        self.assertIn("QSpinBox::down-arrow", style)
        self.assertIn("background: transparent; border: none", style)
        self.assertIn("padding: 6px 32px 6px 12px", style)
        self.assertIn('spinbox.setProperty("forge_spinbox_chevrons_applied", True)', style)

    def test_workspace_navigation_buttons_have_consistent_four_side_outlines(self):
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        normal_rule = theme.split("QPushButton#NavButton {", 1)[1].split("}", 1)[0]
        checked_rule = theme.split("QPushButton#NavButton:checked {", 1)[1].split("}", 1)[0]
        self.assertIn("border: 1px solid #394439", normal_rule)
        self.assertIn("border: 1px solid #83916F", checked_rule)
        self.assertNotIn("border-left", normal_rule)
        self.assertNotIn("border-left", checked_rule)
        self.assertIn("border-radius: 8px", normal_rule)
        self.assertIn("QPushButton#NavButton:checked:hover", theme)

    def test_about_contains_support_links_email_and_gold_treatment(self):
        about = (SRC / "ui" / "pages" / "about_page.py").read_text(encoding="utf-8")
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        self.assertIn('"Biven.txt"', about)
        self.assertIn("def on_enter", about)
        self.assertIn("AboutSupportBoosty", about)
        self.assertIn("AboutSupportDonations", about)
        self.assertIn("AboutSupportPatreon", about)
        self.assertIn('EMAIL_ADDRESS = "narassvetah@gmail.com"', about)
        self.assertIn("QApplication.clipboard().setText(EMAIL_ADDRESS)", about)
        self.assertIn('SupportImageCard(ASSET_DIR / "donations_background.png")', about)
        self.assertIn("QFrame#AboutHero", theme)
        self.assertIn("QPushButton#AboutNavButton", theme)
        self.assertIn("color: #FFFFFF", theme)
        self.assertIn("color: #D6B65F", theme)
        self.assertIn("QFrame#AboutHero {\n    background: #202A22;", theme)
        self.assertIn('button.setObjectName("SocialEmail")', about)
        self.assertIn('social_grid.addWidget(self.email_button, 1, 1)', about)
        self.assertNotIn("AboutSupportEmail", about)

    def test_settings_tabs_use_standard_palette_and_general_settings_are_reflowed(self):
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        settings = (SRC / "ui" / "pages" / "settings_page.py").read_text(encoding="utf-8")
        self.assertNotIn("QTabWidget#SettingsTabs QTabBar::tab:selected", theme)
        self.assertIn("general_layout = QGridLayout(general_page)", settings)
        self.assertIn("general_layout.setColumnStretch(0, 1)", settings)
        self.assertIn("appearance_form.setVerticalSpacing(10)", settings)
        self.assertIn("naming_grid = QGridLayout()", settings)
        self.assertIn("self.save_button.setMinimumWidth(150)", settings)

    def test_support_is_inside_about_not_a_workspace_page(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        main = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        about = (SRC / "ui" / "pages" / "about_page.py").read_text(encoding="utf-8")
        self.assertNotIn('("support", "Support")', navigation)
        self.assertNotIn('"support",', main)
        self.assertNotIn("SupportPage", main)
        self.assertIn("AboutPage(self.set_status)", main)
        self.assertIn("https://boosty.to/narassvetah/donate?forPost=12666627", about)
        self.assertIn("https://www.donationalerts.com/r/narassvetah", about)
        self.assertIn("https://www.patreon.com/narassvewtah/posts/donat-for-pack-175367043", about)

    def test_profile_management_is_embedded_in_settings(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        main = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        settings = (SRC / "ui" / "pages" / "settings_page.py").read_text(encoding="utf-8")
        self.assertNotIn('("naming_presets", "Naming Presets")', navigation)
        self.assertNotIn('"naming_presets",', main)
        self.assertIn("from chernozem_forge.ui.pages.presets import PresetsPage", settings)
        self.assertIn('self.tabs.addTab(self.profiles_page, t("Naming Presets"))', settings)
        self.assertIn("def reload_profile", settings)

    def test_biven_preserves_original_and_appends_user_list_verbatim(self):
        import zipfile
        biven = (SRC / "resources" / "branding" / "Biven.txt").read_text(encoding="utf-8").splitlines()
        original_copy = (SRC / "resources" / "branding" / "Bivis2_original.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(biven), 32)
        self.assertEqual(len(original_copy), 19)
        self.assertEqual(biven[-19:], original_copy)
        self.assertTrue((SRC / "resources" / "branding" / "Bivis2_original.txt").is_file())

    def test_map_conversion_follows_texture_naming_in_navigation(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        main = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        self.assertLess(navigation.index('("texture_naming", "Texture Naming")'), navigation.index('("map_conversion", "Map Conversion")'))
        self.assertLess(main.index('"texture_naming",'), main.index('"map_conversion",'))


    def test_localization_handles_tabs_groups_and_rich_text_placeholders(self):
        i18n = (SRC / "services" / "i18n.py").read_text(encoding="utf-8")
        self.assertIn("QGroupBox", i18n)
        self.assertIn("QTabWidget", i18n)
        self.assertIn("QTextEdit", i18n)
        self.assertIn("widget.setTabText(index, t(widget.tabText(index), language))", i18n)
        self.assertIn("widget.setTitle(t(widget.title(), language))", i18n)

    def test_cf_branding_and_docs_are_packaged_for_windows(self):
        resources = SRC / "resources"
        self.assertTrue((resources / "branding" / "cf_icon.png").is_file())
        self.assertTrue((resources / "branding" / "Biven.txt").is_file())
        self.assertTrue((resources / "app_icon.ico").is_file())
        spec = (PROJECT_ROOT / "CHERNOZEM FORGE.spec").read_text(encoding="utf-8")
        self.assertIn('"chernozem_forge/resources/branding"', spec)
        self.assertIn('"chernozem_forge/resources/docs"', spec)
        self.assertIn('icon=str(app_icon.resolve())', spec)


    def test_texture_context_actions_use_stable_multiselect_snapshot(self):
        source = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        handler = source.split("def _select_from_right_click", 1)[1].split("def mousePressEvent", 1)[0]
        self.assertIn("QItemSelectionModel.SelectionFlag.NoUpdate", handler)
        self.assertLess(handler.index("self.setCurrentCell("), handler.index("self.selectionModel().select(selection, flags)"))
        self.assertIn("self.last_right_click_selected_rows = sorted(selected)", handler)
        self.assertIn("snapshot = self.existing_table.last_right_click_selected_rows", source)
        self.assertIn("preserve_selection_keys=preserved_selection", source)
        self.assertIn("self.existing_table.last_right_click_selected_rows = None", source)

    def test_texture_assignment_splitter_moves_the_complete_lower_block(self):
        source = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        self.assertIn("setChildrenCollapsible(False)", source)
        self.assertIn("setCollapsible(1, False)", source)
        self.assertIn("setHandleWidth(16)", source)
        self.assertIn("setOpaqueResize(True)", source)
        self.assertIn("lower_panel_widget = QWidget()", source)
        self.assertIn("lower_panel_layout.addWidget(image_panel_widget)", source)
        self.assertIn("lower_panel_layout.addWidget(self.delete_originals_check)", source)
        self.assertIn("lower_panel_layout.addWidget(self.apply_existing_button)", source)
        self.assertIn("self.existing_splitter.addWidget(lower_panel_widget)", source)
        self.assertIn("setMinimumHeight(770)", source)
        self.assertIn("setMinimumHeight(500)", source)
        self.assertIn("setSizes([560, 210])", source)
        self.assertIn("setCursor(Qt.CursorShape.SplitVCursor)", source)
        self.assertIn("setMinimumSize(120, 78)", source)
        self.assertIn("height: 14px;", theme)
        self.assertIn("min-height: 14px;", theme)
        self.assertIn("QSplitter#TextureAssignmentSplitter::handle:vertical:hover", theme)

    def test_version_is_synchronized(self):
        init = (SRC / "__init__.py").read_text(encoding="utf-8")
        project = (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('__version__ = "1.4.19"', init)
        self.assertIn('version = "1.4.19"', project)


    def test_dynamic_row_combos_receive_the_custom_popup_style(self):
        batch = (SRC / "ui" / "pages" / "batch_rename.py").read_text(encoding="utf-8")
        textures = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        self.assertIn("style_combo_popups(self.table)", batch)
        self.assertIn("style_combo_popups(self.existing_table)", textures)

    def test_batch_rename_has_per_row_prefix_name_and_suffix_controls(self):
        source = (SRC / "ui" / "pages" / "batch_rename.py").read_text(encoding="utf-8")
        self.assertIn("PROFILE PREFIX", source)
        self.assertIn("name_edit = QLineEdit(previous[1] if previous else \"\")", source)
        self.assertIn("suffix_edit = QLineEdit(previous[2] if previous else \"\")", source)
        self.assertIn("Apply default prefix", source)
        self.assertIn("Apply suffix", source)
        self.assertIn("self.apply_range_from = QSpinBox()", source)
        self.assertIn("self.apply_range_to = QSpinBox()", source)
        self.assertIn("inclusive_row_indices", source)
        self.assertIn("saved_suffixes", source)
        self.assertIn("Save suffix", source)

    def test_map_conversion_is_a_separate_workspace_with_embedded_docs(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        main = (SRC / "ui" / "main_window.py").read_text(encoding="utf-8")
        texture_page = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        map_page = (SRC / "ui" / "pages" / "map_conversion.py").read_text(encoding="utf-8")
        self.assertIn('("map_conversion", "Map Conversion")', navigation)
        self.assertIn('add_page("map_conversion", MapConversionPage', main)
        self.assertNotIn("TextureWorkflowConverter", texture_page)
        self.assertIn('self.tabs.addTab(tab, t("Documentation"))', map_page)
        self.assertNotIn("help_button", map_page)
        self.assertNotIn("def open_help", map_page)
        theme = (SRC / "styles" / "theme.py").read_text(encoding="utf-8")
        self.assertIn("QTabWidget#MapConversionTabs::tab-bar", theme)
        self.assertIn("left: 12px;", theme)
        self.assertTrue((SRC / "resources" / "docs" / "map_conversion_ru.md").is_file())
        self.assertTrue((SRC / "resources" / "docs" / "map_conversion_en.md").is_file())

    def test_asset_preview_uses_stems_but_preserves_physical_extensions(self):
        batch = (SRC / "ui" / "pages" / "batch_rename.py").read_text(encoding="utf-8")
        textures = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        self.assertIn("source.stem", batch)
        self.assertIn("new_name + source.suffix", batch)
        self.assertIn("Path(filename).stem", textures)
        self.assertIn("preview.target.stem", textures)

    def test_texture_preview_alignment_aliases_are_defined(self):
        source = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        self.assertIn("Qt_AlignLeft = Qt.AlignmentFlag.AlignLeft", source)
        self.assertIn("image_panel.addWidget(self.image_preview, 0, Qt_AlignLeft)", source)

    def test_texture_table_rebuild_preserves_selected_file_identity(self):
        source = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        self.assertIn("preferred_source: Path | None = None", source)
        self.assertIn("preferred_key = self._file_key(preferred_source)", source)
        self.assertIn("resolve_selected_row_index(file_keys, preferred_key, previous_row)", source)
        self.assertNotIn("setCurrentCell(0, 0)", source)
        self.assertIn("rebuild_existing_preview(preferred_source=source)", source)
        self.assertIn("preferred_after_rename", source)

    def test_inclusive_from_to_ranges_exist_in_texture_and_assets_workspaces(self):
        batch = (SRC / "ui" / "pages" / "batch_rename.py").read_text(encoding="utf-8")
        textures = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        for source in (batch, textures):
            self.assertIn('QLabel(t("From row"))', source)
            self.assertIn('QLabel(t("To row"))', source)
            self.assertIn("inclusive_row_indices(", source)
        self.assertIn("def _selected_file_rows", batch)
        self.assertIn("def _sync_name_range_limits", textures)

    def test_page_breadcrumb_headers_are_removed(self):
        for relative, marker in (
            ("ui/pages/texture_naming.py", "WORKSPACE / TEXTURES"),
            ("ui/pages/map_conversion.py", "WORKSPACE / MAP CONVERSION"),
            ("ui/pages/batch_rename.py", "WORKSPACE / FILE OPERATIONS"),
            ("ui/pages/settings_page.py", "SYSTEM / PREFERENCES"),
            ("ui/pages/about_page.py", "SYSTEM / PRODUCT"),
        ):
            source = (SRC / relative).read_text(encoding="utf-8")
            self.assertNotIn(f'eyebrow("{marker}")', source, relative)

    def test_texture_and_map_conversion_have_source_deletion_controls(self):
        texture = (SRC / "ui/pages/texture_naming.py").read_text(encoding="utf-8")
        map_page = (SRC / "ui/pages/map_conversion.py").read_text(encoding="utf-8")
        rename = (SRC / "services/rename_service.py").read_text(encoding="utf-8")
        self.assertIn('QCheckBox(t("Delete source textures"))', texture)
        self.assertIn("self.renamer.copy(self.existing_preview", texture)
        self.assertIn('QCheckBox(t("Delete source files"))', map_page)
        self.assertIn("item.source.unlink()", map_page)
        self.assertIn("def copy(self, items: list[RenameItem]", rename)
        self.assertIn('operation_type": "copy"', rename)

    def test_about_donation_card_uses_the_supplied_dimmed_background(self):
        about = (SRC / "ui/pages/about_page.py").read_text(encoding="utf-8")
        theme = (SRC / "styles/theme.py").read_text(encoding="utf-8")
        background = SRC / "resources/branding/donations_background.png"
        self.assertTrue(background.is_file())
        self.assertIn('SupportImageCard(ASSET_DIR / "donations_background.png")', about)
        self.assertIn("shade.setColorAt(0.48, QColor(9, 12, 10, 105))", about)
        self.assertIn("shade.setColorAt(0.0, QColor(9, 12, 10, 145))", about)
        self.assertIn("QFrame#AboutSupportCard", theme)
        self.assertIn("background: transparent;", theme)

    def test_about_social_links_have_labels_email_below_telegram_and_feedback_animation(self):
        about = (SRC / "ui/pages/about_page.py").read_text(encoding="utf-8")
        theme = (SRC / "styles/theme.py").read_text(encoding="utf-8")
        self.assertIn('QPushButton(label if object_name.startswith("Social") else "")', about)
        self.assertIn('social_grid.addWidget(self.email_button, 1, 1)', about)
        self.assertIn('button.setText(t("Copied!"))', about)
        self.assertIn("QPropertyAnimation", about)
        self.assertIn("color: #FFFFFF", theme)

    def test_windows_app_user_model_id_is_set_before_qapplication(self):
        app = (SRC / "app.py").read_text(encoding="utf-8")
        self.assertIn("SetCurrentProcessExplicitAppUserModelID", app)
        self.assertIn('"CHERNOZEM.FORGE.Desktop"', app)
        self.assertLess(app.index("_set_windows_app_user_model_id()"), app.index("QApplication(sys.argv)"))

    def test_editor_controls_use_responsive_rows(self):
        batch = (SRC / "ui" / "pages" / "batch_rename.py").read_text(encoding="utf-8")
        textures = (SRC / "ui" / "pages" / "texture_naming.py").read_text(encoding="utf-8")
        self.assertIn("name_range_row = QHBoxLayout()", batch)
        self.assertIn("range_actions = QHBoxLayout()", batch)
        self.assertIn("image_panel = QHBoxLayout(image_panel_widget)", textures)
        self.assertIn("self.existing_splitter.addWidget(self.existing_table)", textures)
        self.assertIn("el.addWidget(self.existing_splitter, 1)", textures)
        self.assertNotIn("preview_row.addWidget(self.existing_table", textures)

    def test_texture_assignment_supports_shift_ctrl_right_click_and_prefix_map_menus(self):
        texture = (SRC / "ui/pages/texture_naming.py").read_text(encoding="utf-8")
        selection = (SRC / "services/texture_selection.py").read_text(encoding="utf-8")
        self.assertIn("class TextureAssignmentTable", texture)
        self.assertIn("ShiftModifier", texture)
        self.assertIn("ControlModifier", texture)
        self.assertIn('menu.addMenu(t("Prefix"))', texture)
        self.assertIn('menu.addMenu(t("Map"))', texture)
        self.assertIn("setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)", texture)
        self.assertIn("resolve_right_click_selection", selection)
        self.assertIn("rows = self._selected_texture_rows()", texture)
        self.assertNotIn("_selected_texture_rows(clicked_row)", texture)
        self.assertIn("self.existing_prefixes", texture)
        self.assertIn("selection_anchor_row", texture)

    def test_added_texture_table_is_resizable_and_has_per_row_prefix_checkboxes(self):
        texture = (SRC / "ui/pages/texture_naming.py").read_text(encoding="utf-8")
        theme = (SRC / "styles/theme.py").read_text(encoding="utf-8")
        self.assertIn("TextureAssignmentTable(0, 6)", texture)
        self.assertIn('"CURRENT ASSET", "PREFIX", "MAP", "TEXTURE NAME", "NEW TEXTURE NAME", "STATUS"', texture)
        self.assertIn("QSplitter(Qt.Orientation.Vertical)", texture)
        self.assertIn('setObjectName("TextureAssignmentSplitter")', texture)
        self.assertIn("prefix_toggle = QCheckBox(displayed_prefix or", texture)
        self.assertIn("self.existing_prefix_enabled", texture)
        self.assertIn("_prefix_override_for(source)", texture)
        self.assertIn("QSplitter#TextureAssignmentSplitter::handle:vertical", theme)

    def test_map_conversion_has_cryengine_albedo_alpha_and_ddna_workflows(self):
        workflow = (SRC / "services/texture_workflow_converter.py").read_text(encoding="utf-8")
        page = (SRC / "ui/pages/map_conversion.py").read_text(encoding="utf-8")
        self.assertIn("def combine_albedo_alpha", workflow)
        self.assertIn("def normal_gloss_to_ddna", workflow)
        self.assertIn('"albedo_alpha"', page)
        self.assertIn('"normal_gloss_to_ddna"', page)
        self.assertIn("AlbedoWithOpacity", page)
        self.assertIn("AlbedoWithCoverage", page)
        self.assertIn("AlbedoWithGenericAlpha", page)
        self.assertIn("workflow_preview_label", page)
        self.assertIn('for operation_id in ("normal_gloss_to_ddna",):', page)
        self.assertIn("setEnabled(is_cryengine)", page)
        self.assertIn("def _is_cryengine_profile", page)
        self.assertIn('operation == "albedo_alpha" and self._is_cryengine_profile()', page)
        self.assertIn('"albedo_alpha"', page)
        self.assertIn('operation == "albedo_alpha"', page)


if __name__ == "__main__":
    unittest.main()
