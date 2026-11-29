from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    root: Path
    profiles: Path
    settings: Path
    journal: Path
    logs: Path


def get_app_paths() -> AppPaths:
    """Return a writable per-user configuration directory."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif os.environ.get("XDG_CONFIG_HOME"):
        base = Path(os.environ["XDG_CONFIG_HOME"])
    else:
        base = Path.home() / ".config"
    root = base / "CHERNOZEM FORGE"
    return AppPaths(
        root=root,
        profiles=root / "profiles",
        settings=root / "settings.json",
        journal=root / "rename_history.json",
        logs=root / "logs",
    )
