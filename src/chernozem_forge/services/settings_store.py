from __future__ import annotations

from pathlib import Path
import json

from chernozem_forge.services.json_store import read_json, write_json_atomic


DEFAULT_SETTINGS = {
    "active_profile": "CRYENGINE",
    "confirm_before_rename": True,
    "recursive_folder_scan": False,
    "spaces_to_underscores": True,
    "remove_invalid_characters": True,
    "collapse_separators": True,
    "lowercase": False,
    "write_operation_log": True,
    "theme": "Dark Industrial",
    "language": "ru",
    "saved_suffixes": [],
}


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.values = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> dict:
        try:
            stored = read_json(self.path, {})
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            # Preserve a damaged settings file for inspection rather than overwriting it.
            if self.path.exists():
                backup = self.path.with_suffix(self.path.suffix + ".corrupt")
                if not backup.exists():
                    try:
                        self.path.replace(backup)
                    except OSError:
                        pass
            stored = {}
        if isinstance(stored, dict):
            self.values.update({key: value for key, value in stored.items() if key in DEFAULT_SETTINGS})
        suffixes = self.values.get("saved_suffixes", [])
        if not isinstance(suffixes, list):
            suffixes = []
        from chernozem_forge.services.naming import normalize_suffix
        normalized_suffixes = [
            normalize_suffix(value) for value in suffixes if isinstance(value, str)
        ]
        deduplicated: list[str] = []
        seen_suffixes: set[str] = set()
        for value in normalized_suffixes:
            key = value.casefold()
            if value and key not in seen_suffixes:
                seen_suffixes.add(key)
                deduplicated.append(value)
        self.values["saved_suffixes"] = deduplicated
        return dict(self.values)

    def save(self, values: dict | None = None) -> None:
        if values:
            self.values.update({key: value for key, value in values.items() if key in DEFAULT_SETTINGS})
        write_json_atomic(self.path, self.values)

    def naming_options(self):
        from chernozem_forge.services.naming import NamingOptions
        return NamingOptions(
            spaces_to_underscores=bool(self.values["spaces_to_underscores"]),
            remove_invalid_characters=bool(self.values["remove_invalid_characters"]),
            collapse_separators=bool(self.values["collapse_separators"]),
            lowercase=bool(self.values["lowercase"]),
        )
