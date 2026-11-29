# CHERNOZEM FORGE

**Version 1.4.19** · Asset Naming Toolkit for CRYENGINE, UnrealEngine, Godot, Unity and UNIGINE projects.

CHERNOZEM FORGE is a standalone desktop utility for profile-based asset naming, texture preparation, map workflow conversion and safe batch file renaming. It does not require an installed game engine and does not claim that starter profiles are official engine standards.

## Features

### Texture Naming
- Generate texture filename sets using the active profile's map prefixes and suffixes.
- Assign a map, leading prefix, base name and suffix per selected source file.
- Toggle the profile texture prefix independently for each row with a checkbox; the Map selector remains a separate column.
- Drag the divider to move the complete lower preview/action block down and give the added-texture table more vertical space.
- Choose whether to rename source textures in place or create renamed copies while retaining originals; copy operations can be undone from the operation journal.
- Use Shift + right-click to select a row range and Ctrl + right-click to toggle individual rows; the Prefix and Map context submenus apply profile prefixes or texture-map suffixes to the whole selection.
- Apply one base name to the first N rows and preview every proposed target before renaming.
- Preview source images; asset names shown in previews omit the file extension while file operations preserve the real extension.

### Map Conversion
- Opens as a separate workspace immediately after Texture Naming.
- Contains file-format conversion, PBR/normal/channel workflows and built-in documentation.
- Convert common image formats (TIFF, PNG, JPEG, BMP, WEBP and TGA) without overwriting existing files; optionally delete original files after all outputs are verified.
- Convert Roughness to Specular/Glossiness; optionally provide Base Color and Metallic for the F0 estimate.
- Convert Metallic/Roughness inputs to Specular/Glossiness using Base Color and Metallic.
- Estimate Metallic/Roughness from Specular/Glossiness and Base Color. This reverse conversion is approximate because the two PBR parameterizations are not uniquely invertible.
- Convert tangent-space normal maps between DirectX and OpenGL by inverting the green channel.
- Pack grayscale detail or mask images into RGBA channels.
- Combine Albedo RGB with a grayscale alpha mask to create a generic RGBA PNG. With a CRYENGINE profile, get guidance for CryTIF alpha presets (`AlbedoWithOpacity`, `AlbedoWithCoverage`, or `AlbedoWithGenericAlpha`); the preset is not embedded in the PNG.
- For the CRYENGINE profile, pack Normal Map RGB with Gloss in Alpha into a DDNA-style PNG using the `_ddna` suffix. Compile intermediate PNGs with the CRYENGINE CryTIF / Resource Compiler pipeline.
- Profile presets record the target PBR workflow, normal-map convention and packed-channel layout. Check these against the import settings in your engine/project.

### Assets
- Add individual files or folders, optionally including subfolders.
- Set a prefix/category, base name and suffix independently for each row.
- Save reusable suffixes in local settings; suffixes are normalized to start with one underscore.
- Apply a shared name, default prefix or suffix through the first N rows.
- Preview all targets and block missing files, duplicate targets and existing-file collisions.
- Use safe two-phase staging for rename cycles; the latest operation can be undone while its safety checks still pass.

### Settings and profile management
- Application preferences, language and appearance remain in Settings.
- Includes Kazakh (`kk`, Қазақ тілі) alongside the existing language options; untranslated interface strings explicitly fall back to English.
- Full profile management is now an inner `Naming Presets` tab inside Settings.
- Settings uses a balanced two-column layout for general preferences; About keeps its gold support accents while the product identity panel follows the standard green palette.
- Includes starter profiles for `CRYENGINE`, `UnrealEngine`, `Godot`, `Unity` and `UNIGINE`. Each built-in profile description states its target engine-version family in English; these are naming/workflow targets, not a guarantee of SDK or asset-format compatibility.
- Copy any built-in or custom profile; copies are named `<Profile> - Copy` (numbered if needed) and are editable.
- Configure asset categories, per-map prefixes/suffixes, PBR workflow, normal convention and channel packing layout.
- Import, export, edit and delete custom profiles. Built-in profiles remain read-only.

### About, support and branding
- The gold-accented About page contains product identity, voluntary support links to Boosty, DonationAlerts and Patreon, plus social/community links.
- The Email button copies `narassvetah@gmail.com` to the clipboard. No donor leaderboard or external account sync is used.
- Uses the supplied, dimmed artwork as the About support-card background while keeping donation buttons on opaque branded surfaces.
- Rotates through the supplied, unlocalized lines in `resources/branding/Biven.txt` whenever About is entered.
- Support is voluntary; all application functionality remains free.

## Requirements

- Windows 10 or Windows 11 for the packaged desktop build.
- Python 3.11 or newer.
- PySide6 6.8 or newer, Pillow 10 or newer, and NumPy 1.26 or newer (installed from `requirements.txt`).

## Start without Command Prompt (Windows)

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/) and keep the Python Launcher (`py`) enabled.
2. Extract the complete source archive into a writable folder.
3. Double-click **`START CHERNOZEM FORGE.vbs`**.

The VBS launcher runs the setup helper invisibly. On the first launch it creates a local `.venv` environment and installs PySide6, Pillow and NumPy from `requirements.txt` (an internet connection is needed once). It then starts the GUI through `pythonw.exe`, so no Command Prompt window appears. Subsequent launches reuse the existing environment.

If startup fails, the launcher displays a message and records details in `%LOCALAPPDATA%\CHERNOZEM FORGE\logs\launcher.log`. The regular `run_windows.bat` remains available for visible troubleshooting.

For manual development from PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
python -m chernozem_forge
```

## Windows application icon

The Windows build embeds `resources/app_icon.ico` into the EXE and also bundles it as a runtime resource for the Qt window/taskbar icon. The production Inno Setup script installs a standalone `CHERNOZEM FORGE.ico` beside the EXE and assigns that icon plus the matching `CHERNOZEM.FORGE.Desktop` AppUserModelID to Start Menu and desktop shortcuts. Rebuild the PyInstaller application before recompiling the installer after icon-related source changes.

## Build a Windows application folder

Run `build_windows.bat`. It installs runtime/build requirements and uses `CHERNOZEM FORGE.spec` to create:

`dist\CHERNOZEM FORGE\CHERNOZEM FORGE.exe`

Copy the complete `dist\CHERNOZEM FORGE` directory to the target PC, not only the executable.

## Data location

- Windows: `%LOCALAPPDATA%\CHERNOZEM FORGE\`
- Linux development fallback: `~/.config/CHERNOZEM FORGE/`

The data directory contains user profiles, settings, rename history and application logs. Removing the application folder does not remove this user data.

## Safety notes

- Preview must contain no blocked rows before a rename can be applied.
- Existing unrelated targets are never overwritten.
- Batch rename stays within each source file's directory.
- Texture conversion creates new outputs and preserves the originals.
- Specular/Glossiness to Metallic/Roughness is an estimate; always inspect the converted material maps.
- Keep backups of important asset directories before bulk operations.

## Tests

Run from the repository root:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

The test suite covers naming, profiles, localization resources, safe rename/undo, image conversion and PBR/normal/channel workflow transforms. A full interactive Windows GUI and PyInstaller build should also be smoke-tested on the target Windows environment.

## Localization coverage

The application supports 33 locale variants. Russian and English contain the complete canonical UI key set. Other language packs retain their reviewed translations and declare missing entries in `__fallback_to_english__`; missing strings display the canonical English text rather than Russian or stale text. See `LOCALIZATION_COVERAGE.md` for the per-locale translation counts. This report distinguishes actual native translations from English fallback and should be used to plan further translation review.
