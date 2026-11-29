# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

ROOT = Path(SPECPATH)
PACKAGE = ROOT / "src" / "chernozem_forge"
RESOURCES = PACKAGE / "resources"

resource_dirs = (
    (RESOURCES / "profiles", "chernozem_forge/resources/profiles"),
    (RESOURCES / "i18n", "chernozem_forge/resources/i18n"),
    (RESOURCES / "branding", "chernozem_forge/resources/branding"),
    (RESOURCES / "docs", "chernozem_forge/resources/docs"),
)
datas = [
    (str(source), destination)
    for source, destination in resource_dirs
    if source.is_dir()
]

app_icon = RESOURCES / "app_icon.ico"
if not app_icon.is_file():
    raise FileNotFoundError(f"Required application icon is missing: {app_icon}")
# Ship the ICO as a runtime resource for the Qt window/taskbar icon as well
# as embedding it into the Windows executable below.
datas.append((str(app_icon), "chernozem_forge/resources"))


a = Analysis(
    [str(PACKAGE / "app.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CHERNOZEM FORGE",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(app_icon.resolve()),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="CHERNOZEM FORGE",
)
