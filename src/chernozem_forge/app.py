from __future__ import annotations

import ctypes
import logging
import sys
from pathlib import Path

from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from chernozem_forge.paths import get_app_paths
from chernozem_forge.services.i18n import set_language
from chernozem_forge.services.profile_store import ProfileStore
from chernozem_forge.services.settings_store import SettingsStore
from chernozem_forge.styles.industrial_style import IndustrialCheckStyle, style_combo_popups
from chernozem_forge.styles.theme import DARK_THEME, GRAPHITE_THEME
from chernozem_forge.ui.main_window import MainWindow


def _set_windows_app_user_model_id() -> None:
    """Give Windows a stable identity so the taskbar uses the packaged app icon."""
    if sys.platform != "win32":
        return
    try:
        set_app_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        set_app_id.argtypes = [ctypes.c_wchar_p]
        set_app_id.restype = ctypes.c_long
        result = set_app_id("CHERNOZEM.FORGE.Desktop")
        if result < 0:
            logging.error("Windows rejected the AppUserModelID (HRESULT 0x%08X).", result)
    except (AttributeError, OSError):
        logging.exception("Could not set the Windows AppUserModelID.")


def _resolve_application_icon() -> QIcon:
    """Find the packaged icon in source and PyInstaller onedir layouts.

    The EXE receives an embedded ICO from the spec file, while this runtime
    lookup supplies the Qt window/taskbar icon. The root-level ICO is also
    installed by Inno Setup as a reliable fallback.
    """
    module_dir = Path(__file__).resolve().parent
    executable_dir = Path(sys.executable).resolve().parent
    candidates: list[Path] = [
        module_dir / "resources" / "app_icon.ico",
        executable_dir / "CHERNOZEM FORGE.ico",
        executable_dir / "_internal" / "chernozem_forge" / "resources" / "app_icon.ico",
        executable_dir / "chernozem_forge" / "resources" / "app_icon.ico",
        module_dir / "resources" / "branding" / "cf_icon.png",
    ]

    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        root = Path(bundle_root)
        candidates.extend(
            [
                root / "chernozem_forge" / "resources" / "app_icon.ico",
                root / "chernozem_forge" / "resources" / "branding" / "cf_icon.png",
            ]
        )

    for candidate in candidates:
        if not candidate.is_file():
            continue
        icon = QIcon(str(candidate))
        if not icon.isNull():
            logging.info("Application icon loaded from: %s", candidate)
            return icon

    logging.error("Application icon could not be found. Checked: %s", candidates)
    return QIcon()


def main() -> int:
    paths = get_app_paths()
    paths.root.mkdir(parents=True, exist_ok=True)
    paths.logs.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=paths.logs / "application.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        encoding="utf-8",
    )

    _set_windows_app_user_model_id()
    app = QApplication(sys.argv)
    app.setApplicationName("CHERNOZEM FORGE")
    app.setOrganizationName("CHERNOZEM")
    app.setFont(QFont("Segoe UI", 10))

    application_icon = _resolve_application_icon()
    if not application_icon.isNull():
        app.setWindowIcon(application_icon)

    # Keep the Fusion layout metrics, but paint all checkbox states as clean tick marks.
    industrial_style = IndustrialCheckStyle("Fusion")
    app.setStyle(industrial_style)

    profiles = ProfileStore(paths.profiles)
    settings = SettingsStore(paths.settings)
    set_language(settings.values.get("language", "ru"))

    app.setStyleSheet(
        GRAPHITE_THEME
        if settings.values.get("theme") == "High Contrast Graphite"
        else DARK_THEME
    )

    available = {profile["name"].casefold() for profile in profiles.list_profiles()}
    active_profile = str(settings.values.get("active_profile", "")).casefold()
    retired_profiles = {"outside", "default", "custom project", "cryengine gamesdk", ""}

    if active_profile in retired_profiles or active_profile not in available:
        settings.values["active_profile"] = "CRYENGINE"
        settings.save()

    window = MainWindow(paths, profiles, settings)
    if not application_icon.isNull():
        window.setWindowIcon(application_icon)
    style_combo_popups(window)
    window.show()
    logging.info(
        "Application started, active profile: %s",
        settings.values.get("active_profile"),
    )
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
