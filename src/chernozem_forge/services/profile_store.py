from __future__ import annotations

import json
import re
from importlib.resources import files
from pathlib import Path
from typing import Any

from chernozem_forge.services.json_store import read_json, write_json_atomic
from chernozem_forge.services.naming import normalize_suffix


class ProfileError(ValueError):
    pass


class ProfileStore:
    BUILT_IN_NAMES = {"cryengine", "unrealengine", "godot", "unity", "unigine"}
    LEGACY_NAMES = {"outside", "default", "custom project", "cryengine gamesdk"}

    def __init__(self, profile_dir: Path) -> None:
        self.profile_dir = profile_dir
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        """Install immutable engine presets and remove retired starter profiles."""
        # Retired starter profiles are removed from the per-user profile folder
        # during the one-time migration. Any active-profile reference is migrated
        # by app.py / SettingsStore to CRYENGINE.
        for legacy_file in ("OUTSIDE.json", "Default.json", "Custom_Project.json", "CRYENGINE_GameSDK.json"):
            try:
                (self.profile_dir / legacy_file).unlink(missing_ok=True)
            except OSError:
                pass
        resource_dir = files("chernozem_forge").joinpath("resources", "profiles")
        try:
            for filename in ("CRYENGINE.json", "UnrealEngine.json", "Godot.json", "Unity.json", "UNIGINE.json"):
                entry = resource_dir.joinpath(filename)
                destination = self.profile_dir / filename
                # Built-ins are reset from bundled resources each launch so
                # they remain standard and cannot be changed by editing JSON.
                destination.write_bytes(entry.read_bytes())
        except (FileNotFoundError, OSError, TypeError):
            pass

    @staticmethod
    def validate(data: Any) -> dict:
        if not isinstance(data, dict):
            raise ProfileError("Profile JSON must contain an object.")
        name = str(data.get("name", "")).strip()
        reserved_names = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
        if (not name or len(name) > 64 or any(ch in name for ch in '<>:"/\\|?*')
                or any(ord(ch) < 32 for ch in name) or name.split(".")[0].upper() in reserved_names):
            raise ProfileError("Profile name is empty, reserved by Windows, or contains invalid filename characters.")
        categories = data.get("categories", [])
        maps = data.get("texture_maps", [])
        if not isinstance(categories, list) or not isinstance(maps, list):
            raise ProfileError("'categories' and 'texture_maps' must be arrays.")
        normalized_categories: list[dict[str, str]] = []
        seen_categories: set[str] = set()
        for row in categories:
            if not isinstance(row, dict):
                raise ProfileError("Each category must be an object with name and prefix.")
            category = str(row.get("name", "")).strip()
            prefix = str(row.get("prefix", "")).strip()
            if not category:
                raise ProfileError("Category names cannot be empty.")
            key = category.casefold()
            if key in seen_categories:
                raise ProfileError(f"Duplicate category: {category}")
            seen_categories.add(key)
            if any(ch in prefix for ch in '<>:"/\\|?*') or any(ord(ch) < 32 for ch in prefix):
                raise ProfileError(f"Invalid character in prefix for category '{category}'.")
            normalized_categories.append({"name": category, "prefix": prefix})
        normalized_maps: list[dict[str, Any]] = []
        seen_maps: set[str] = set()
        for row in maps:
            if not isinstance(row, dict):
                raise ProfileError("Each texture map must be an object.")
            map_name = str(row.get("name", "")).strip()
            prefix = str(row.get("prefix", "")).strip()
            suffix = normalize_suffix(str(row.get("suffix", "")))
            if not map_name or not suffix:
                raise ProfileError("Texture map names and suffixes cannot be empty.")
            if (prefix.startswith(".") or any(ch in prefix for ch in '<>:"/\\|?*')
                    or any(ord(ch) < 32 for ch in prefix)):
                raise ProfileError(f"Invalid texture prefix: {prefix}")
            if suffix.startswith(".") or any(ch in suffix for ch in '<>:"/\\|?*') or any(ord(ch) < 32 for ch in suffix):
                raise ProfileError(f"Invalid texture suffix: {suffix}")
            if suffix.casefold() in seen_maps:
                raise ProfileError(f"Duplicate texture suffix: {suffix}")
            seen_maps.add(suffix.casefold())
            normalized_maps.append({"name": map_name, "prefix": prefix, "suffix": suffix, "enabled": bool(row.get("enabled", True))})
        workflows = data.get("texture_workflows", {})
        if workflows is None:
            workflows = {}
        if not isinstance(workflows, dict):
            raise ProfileError("'texture_workflows' must be an object.")
        normal_convention = str(workflows.get("normal_convention", "DirectX"))
        if normal_convention not in {"DirectX", "OpenGL"}:
            raise ProfileError("Normal convention must be DirectX or OpenGL.")
        pbr_workflow = str(workflows.get("pbr_workflow", "Metallic-Roughness"))
        if pbr_workflow not in {"Metallic-Roughness", "Specular-Glossiness"}:
            raise ProfileError("Unsupported PBR workflow.")
        packed_layout = str(workflows.get("packed_layout", "Separate"))
        if packed_layout not in {"Separate", "ORM", "Metallic-Smoothness", "Custom"}:
            raise ProfileError("Unsupported packed texture layout.")
        normalized_workflows = {
            "normal_convention": normal_convention,
            "pbr_workflow": pbr_workflow,
            "packed_layout": packed_layout,
        }
        return {
            "schema_version": 1,
            "name": name,
            "engine_target": str(data.get("engine_target", "Custom project")).strip() or "Custom project",
            "description": str(data.get("description", "")).strip(),
            "categories": normalized_categories,
            "texture_maps": normalized_maps,
            "texture_workflows": normalized_workflows,
            "built_in": name.casefold() in ProfileStore.BUILT_IN_NAMES,
        }

    @staticmethod
    def _filename(name: str) -> str:
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_-")
        return (slug or "profile") + ".json"

    def list_profiles(self) -> list[dict]:
        profiles: list[dict] = []
        for path in sorted(self.profile_dir.glob("*.json"), key=lambda p: p.stem.casefold()):
            try:
                profiles.append(self.validate(read_json(path, {})))
            except (OSError, json.JSONDecodeError, ProfileError):
                continue
        return profiles

    def get(self, name: str) -> dict:
        for profile in self.list_profiles():
            if profile["name"].casefold() == name.casefold():
                return profile
        raise ProfileError(f"Profile not found: {name}")

    def is_builtin(self, name: str) -> bool:
        return str(name).casefold() in self.BUILT_IN_NAMES

    def save(self, data: dict, previous_name: str | None = None) -> dict:
        profile = self.validate(data)
        if previous_name and (self.is_builtin(previous_name) or previous_name.casefold() in self.LEGACY_NAMES):
            raise ProfileError(f"'{previous_name}' is a protected or retired starter profile and cannot be modified.")
        if self.is_builtin(profile["name"]):
            raise ProfileError(f"'{profile['name']}' is a standard engine profile and cannot be replaced.")
        if profile["name"].casefold() in self.LEGACY_NAMES:
            raise ProfileError(f"'{profile['name']}' is a retired starter profile name and cannot be reused.")
        profile["built_in"] = False
        target = self.profile_dir / self._filename(profile["name"])
        if previous_name and previous_name.casefold() != profile["name"].casefold():
            old = self.profile_dir / self._filename(previous_name)
            if old.exists() and target.exists() and old.resolve() != target.resolve():
                raise ProfileError(f"A profile named '{profile['name']}' already exists.")
        elif target.exists():
            existing = self.validate(read_json(target, {}))
            if existing["name"].casefold() != profile["name"].casefold():
                raise ProfileError(f"A profile file already exists: {target.name}")
        write_json_atomic(target, profile)
        if previous_name and previous_name.casefold() != profile["name"].casefold():
            old = self.profile_dir / self._filename(previous_name)
            if old.exists() and old.resolve() != target.resolve():
                old.unlink()
        return profile

    def delete(self, name: str) -> None:
        if self.is_builtin(name):
            raise ProfileError("Standard engine profiles cannot be deleted.")
        path = self.profile_dir / self._filename(name)
        if not path.exists():
            raise ProfileError(f"Profile not found: {name}")
        path.unlink()

    def import_file(self, source: Path) -> dict:
        try:
            data = read_json(source, {})
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProfileError(f"Could not read profile JSON: {exc}") from exc
        return self.save(data)

    def export_file(self, name: str, destination: Path) -> None:
        profile = self.get(name)
        write_json_atomic(destination, profile)
    def clone_as_copy(self, source_name: str) -> dict:
        """Create an editable copy of any profile, including a built-in preset."""
        source = self.get(source_name)
        base_name = f"{source['name']} - Copy"
        existing = {profile["name"].casefold() for profile in self.list_profiles()}
        candidate = base_name
        number = 2
        while candidate.casefold() in existing:
            candidate = f"{base_name} {number}"
            number += 1

        data = {
            "schema_version": 1,
            "name": candidate,
            "engine_target": source.get("engine_target", source["name"]),
            "description": f"Copy of {source['name']}",
            "categories": [dict(row) for row in source.get("categories", [])],
            "texture_maps": [dict(row) for row in source.get("texture_maps", [])],
            "texture_workflows": dict(source.get("texture_workflows", {})),
        }
        return self.save(data)

