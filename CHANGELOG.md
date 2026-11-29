# Changelog

## 1.4.19
- Hardened Windows icon delivery: added runtime icon-path resolution for PyInstaller onedir layouts, retained a root-level ICO fallback, and documented explicit taskbar/shortcut identity pairing.
- Added `START CHERNOZEM FORGE.vbs` for launching the source project without a visible Command Prompt window.
- Added a hidden first-run bootstrap that creates `.venv`, checks Python 3.11+, installs runtime dependencies when needed, and launches the GUI through `pythonw.exe`.
- Added launcher diagnostics in `%LOCALAPPDATA%/CHERNOZEM FORGE/logs/launcher.log` and documented troubleshooting.
- Kept the regular visible launcher for diagnostics; the PyInstaller build remains windowed with `console=False`.


## 1.4.18
- Increased the default vertical space allocated to the Individual Texture Assignment texture list so substantially more added texture rows are visible immediately.
- Kept the existing table/lower-preview splitter available for optional manual resizing; no page cards, assignment controls, or About artwork were moved or restyled.
- Based this release directly on v1.4.16, retaining its original red donation-card artwork and prior features.

## 1.4.16
- Changed the Individual Texture Assignment splitter so the complete lower block (image preview, usage hints, source-file option and Apply button) is the lower splitter pane. Dragging the divider down now moves that entire block down and gives the texture table more vertical room.
- Added the user's supplied donation artwork as the About support card background. The image is darkened at paint time with a charcoal overlay and gradient so platform logos and donation buttons remain legible; the existing olive/gold palette and community card are unchanged.
- Added regression checks for the lower-pane composition and the dimmed donation background asset.

## 1.4.15
- Fixed Shift/Ctrl + right-click multi-selection so changing Prefix or Map applies to every selected texture instead of collapsing to the clicked row. The clicked current cell is now set with `NoUpdate`, and the context action receives an immutable snapshot of selected row indexes.
- Preserve the exact selected file identities when applying a bulk Prefix or Map operation and rebuilding the texture preview table.
- Reworked the texture-list splitter: the divider has a wider, more visible grab area and split cursor; the preview pane can collapse so the table can use more vertical space.
- Reduced restrictive minimum heights for the table and preview pane; preview scaling now respects the available panel size.
- Kept the existing Kazakh (`kk`) locale unchanged.

## 1.4.14
- Made the Individual Texture Assignment area vertically resizable with a draggable splitter between the texture table and image preview, allowing users to allocate more height to the table and display more rows.
- Added a dedicated per-row Prefix checkbox column showing the active profile's Textures prefix (for example `TX_`); the existing Map selector remains separate, and the assigned prefix can be toggled without losing the selected prefix choice.
- Kept the Prefix and Map right-click context submenus and preserved row selections, map assignments, prefix state and custom names when rebuilding previews or completing rename/copy operations.
- Added Kazakh (`kk`, Қазақ тілі) to the language picker, with reviewed translations for core navigation, table controls, settings, and common file operations. Untranslated keys use explicit English fallback.
- Re-audited all 33 locale resources: canonical key coverage and fallback declarations are synchronized; added duplicate-key, required-string and shared-helper localization regression checks.

## 1.4.13
- Expanded the built-in UNIGINE asset naming categories with `mesh_`, `skin_`, `mat_`, `anim_`, `skel_`, `world_`, `vfx_`, and `sfx_` conventions while retaining the other existing categories.
- Added Shift + right-click range selection and Ctrl + right-click row toggling in Individual Texture Assignment; the Prefix and Map context submenus apply to all selected rows and selection survives preview rebuilds.
- Extended per-row texture naming with an independent category prefix that can replace an existing built-in profile prefix without changing the map suffix or source extension.
- Added English target-engine version notes to all five built-in profile descriptions, with an explicit compatibility disclaimer.
- Added a generic Albedo + Alpha → RGBA workflow, with CRYENGINE-specific CryTIF alpha-preset guidance (`AlbedoWithOpacity`, `AlbedoWithCoverage`, `AlbedoWithGenericAlpha`).
- Added CRYENGINE Normal RGB + Gloss Alpha → DDNA-style RGBA workflow using the `_ddna` suffix. Both new workflows create PNG intermediates, preserve sources, validate matching dimensions, and avoid overwriting existing outputs.
- Updated Map Conversion documentation and localization resources; existing workspaces and workflows remain available.

## 1.4.12
- Added a protected built-in `UNIGINE` profile for UNIGINE 2.
- Added documented texture-import postfixes: `_alb`, `_d`, `_sh`, `_s`, `_n`, `_nrgb`, `_a`, `_h`, `_l`, `_e`, `_m`, `_c`, `_vp`, `_v`, and `_ies`.
- Set the profile defaults to DirectX normal maps, Metallic-Roughness, and custom packed channels; documented the `mesh_base` Shading RGBA channel layout.
- Documented the source-image import workflow, native runtime `.texture` assets, and the option to keep DDS unchanged.
- Preserved existing profile behavior and all existing workspaces.

## 1.4.11
- Removed page-level workspace/system breadcrumb labels and the redundant sidebar workbench/footer labels while retaining page titles and navigation.
- Changed the About page CHERNOZEM FORGE identity text to white.
- Added a Delete source textures option to individual texture assignment: checked mode renames files in place; unchecked mode creates renamed copies and retains originals. Copy operations are journalled and undoable from Assets.
- Added a Delete source files option to format conversion. Original sources are removed only after every converted output is verified.
- Added visible text labels to social buttons; placed Email directly under Telegram and animated its copied confirmation.
- Set a stable Windows AppUserModelID before QApplication startup so the packaged icon is associated with the running taskbar application.

## 1.4.10
- Kept the About page title, sidebar item and donation card gold, while restoring the CHERNOZEM FORGE identity hero to the standard green palette.
- Moved the copy-to-clipboard email contact from the donation card into the Community / Contact card and styled it with the standard community palette.
- Restored standard olive/green styling for the General Settings and Naming Presets tabs.
- Rebuilt the General Settings page as a balanced two-column card layout with aligned appearance controls, grouped normalization options, clearer local-data presentation and a dedicated save action.


## 1.4.9
- Moved Boosty, DonationAlerts, Patreon and the copy-to-clipboard email contact back into the About page; removed the separate Support workspace.
- Moved full profile management into a dedicated inner tab inside Settings; the top-bar active-profile selector remains available.
- Restyled About with a restrained gold palette, including its hero panel, support card and sidebar navigation item.
- Added the reviewed English/Russian label for the General Settings sub-tab and explicit English fallback metadata for the other locales.

## 1.4.8
- Added a dedicated gold-accented Support workspace with Boosty, DonationAlerts, Patreon and a copy-to-clipboard email contact button.
- Moved donation-platform buttons out of About; About now focuses on product identity and social/community links.
- Expanded `resources/branding/Biven.txt` to 32 lines by appending the user's `Bivis2.txt` entries verbatim; the original 13 lines were preserved unchanged.
- Kept `Bivis2_original.txt` in branding resources as an untouched copy of the supplied addition list.
- Added English/Russian labels for the Support page and explicit English fallback metadata for other locales.


## 1.4.7
- Shifted the Map Conversion workspace tab bar 12 px to the right so the three tabs sit more comfortably inside the rounded content pane.
- Removed the redundant Help shortcut from the page header; the Documentation tab remains directly available.

## 1.4.6
- Expanded the localization pipeline to handle tab titles, group-box captions, dialog titles and rich-text placeholders in addition to labels, buttons, combo boxes and table headers.
- Made shared UI helpers translate text at construction time, so dynamically created controls follow the active language immediately.
- Added explicit per-locale English-fallback metadata for every untranslated canonical UI key; this avoids leaving Russian or stale-language text in a selected locale and makes remaining translation coverage auditable.
- Completed the English and Russian source dictionaries for all current UI keys.
- Refined workspace navigation buttons with a consistent visible outline on all four sides, clearer active/hover states and no left-only accent rail.

## 1.4.5
- Replaced apply-through-row controls with inclusive From row / To row ranges in Texture Naming and Assets.
- Range bounds stay within the number of loaded files and adjust safely when the file list changes.
- Assets range applies independently to the selected interval for name, profile prefix and suffix actions.
- Removed the left accent rail from the active workspace navigation item; active state now uses its surface and text treatment.


## 1.4.4
- Reworked combo popup framing to use one antialiased Qt stylesheet border with inset transparent list content; removed the hard QRegion mask that caused uneven border edges.
- Styled the “through row” spin control with symmetric inset spacing and transparent up/down buttons using packaged chevron assets.
- Preserved the selected texture row by stable source-file identity during table rebuilds, including assignment/name edits and post-rename refreshes.

## 1.4.3
- Replaced the custom QStyle arrow primitive with a packaged PNG chevron assigned through the QComboBox down-arrow subcontrol, avoiding platform-dependent primitive painting.
- Restored native popup window clipping with a rounded QRegion mask while keeping an opaque popup surface to prevent rectangular background spill and compositor-black corners.
- Added a regression test for the arrow asset, combo subcontrol stylesheet, and rounded popup mask.


## 1.4.2
- Replaced the stylesheet triangle with an antialiased vector chevron painted by the Qt proxy style, avoiding the square fallback glyph on Windows.
- Made combo popup windows opaque, removed native drop shadows/masking and allowed the rounded frame surface to show through the item-view viewport to eliminate black popup edges.
- Restored a visible 3 px olive left accent on the active workspace navigation button.

## 1.4.1
- Moved image format conversion and PBR/normal/channel workflows into a dedicated Map Conversion workspace.
- Added built-in Russian/English Map Conversion documentation and a Help shortcut.
- Added reusable saved suffixes in Assets; suffixes are normalized to a single leading underscore.
- Asset-name previews omit physical extensions while rename operations preserve the source extension.
- Improved combo popup clipping/background and replaced platform-dependent arrows with a stylesheet down indicator.
- Added regression coverage for the workspace layout, extensionless asset labels and suffix persistence.

## 1.4.0
- Replaced the About hero monogram with the original CF logo; the same artwork is packaged as the application/window icon.
- Added a random, untranslated About-page line loaded from `resources/branding/Biven.txt`; a new line is selected when the page is opened.
- Removed Name Generator from the workspace; Texture Naming is now the first workspace.
- Added profile duplication as `<Profile> - Copy` with collision-safe numbered copies.
- Added per-map prefixes to profile data and per-file base-name overrides/range application in texture assignment.
- Expanded Batch Rename with row-specific prefix, name and suffix controls plus apply-through-row actions.
- Added profile-level normal-map convention, PBR workflow and packed-channel layout settings.
- Added roughness/metallic ↔ specular/glossiness conversion, DirectX/OpenGL normal conversion and RGBA detail/mask channel packing.
- Donation buttons now display centered logos only; Boosty has a darker surface, and Email copies the contact address to the clipboard.
- Removed the active navigation rail stripe and refined combo-box popup framing/chevrons.
- Added modest Russian UI wording refinements.

## 1.3.6
- Consolidated the accumulated interface, localization and packaging fixes into the canonical source tree.
- Simplified the top bar to branding and the active-profile selector; Settings remains available from workspace navigation.
- Moved language selection exclusively to Settings and reused the shared scrollable locale picker.
- Added Serbian in Cyrillic (`sr`) and Latin (`sr_Latn`); the locale registry now contains 32 options.
- Updated the Boosty support button to the specified donation-post URL.
- Ensured PyInstaller includes the application's branding SVGs; added optional loading and EXE packaging for `resources/app_icon.ico`.
- Removed generated environments, build output, duplicate payload files and obsolete patch/repair scripts from the source distribution.

## 1.3.2
- Added Boosty, Donations Alerts and Patreon support buttons with supplied SVG logos and destinations.
- Added YouTube, Telegram, ArtStation, Discord and email links.
- Added custom combo-box popup rendering with rounded rows and a visible olive chevron.

## 1.3.1
- Added Swedish, Japanese, Spanish, Catalan, Basque, Galician, Czech, Dutch, Frisian, Turkish, Italian and Danish locale options.
- Added native-script names and localized core navigation/actions; untranslated strings fall back to English.

## 1.3.0
- Replaced the oversized marketing slogan in the About panel with the understated “FROM VORONEZH” origin line.
- Added the first expanded locale set and initial translations for core UI labels.
- Added right-to-left layout for Urdu and locale-aware font selection for complex scripts.

## 1.2.4
- Refined combo boxes with a custom olive chevron and rounded popup menus.
- Updated the About identity line and product tagline.

## 1.2.3
- Removed the right-side context panel and numeric navigation prefixes.
- Refined checkbox indicators and retained active profile/operation status in the status bar.

## 1.2.2
- Refined the graphite/olive workstation UI, card surfaces, controls, navigation and status hierarchy.

## 1.2.1
- Updated the CRYENGINE Static Mesh Entity prefix to `SME_` and simplified About/top-bar branding.

## 1.2.0
- Added per-texture suffix assignment, image preview and safe image conversion.
- Added `TX_` texture naming to built-in profiles and Batch Rename.
- Added protected starter profiles, profile migration and safe batch-rename undo.

## 1.1.0
- Added English/Russian localization and two appearance themes.
