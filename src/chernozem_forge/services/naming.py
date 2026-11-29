from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


# File extensions accidentally pasted into a base name should never become part
# of the generated asset name. This intentionally covers common DCC, model,
# image, audio and archive formats rather than relying on the current OS.
KNOWN_ASSET_EXTENSIONS = {
    ".fbx", ".obj", ".blend", ".max", ".ma", ".mb", ".abc", ".usd", ".usdz",
    ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".tga", ".dds", ".exr", ".bmp",
    ".webp", ".gif", ".psd", ".tif", ".hdr", ".wav", ".mp3", ".ogg", ".flac",
    ".aif", ".aiff", ".mp4", ".mov", ".avi", ".zip", ".7z", ".rar",
}


@dataclass(frozen=True)
class NamingOptions:
    spaces_to_underscores: bool = True
    remove_invalid_characters: bool = True
    collapse_separators: bool = True
    lowercase: bool = False
    strip_edges: bool = True


def strip_known_extensions(value: str) -> str:
    """Strip one or more known file extensions accidentally included in a name."""
    name = str(value).strip()
    while True:
        suffix = Path(name).suffix
        if not suffix or suffix.casefold() not in KNOWN_ASSET_EXTENSIONS:
            return name
        name = name[:-len(suffix)].rstrip()


def normalize_asset_name(value: str, options: NamingOptions | None = None) -> str:
    """Normalize a user-entered asset name without changing its meaning."""
    options = options or NamingOptions()
    name = strip_known_extensions(value)
    if options.spaces_to_underscores:
        name = re.sub(r"\s+", "_", name)
    if options.remove_invalid_characters:
        # Windows-invalid filename characters plus control characters.
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name)
    if options.collapse_separators:
        name = re.sub(r"[_-]{2,}", "_", name)
    if options.strip_edges:
        name = name.strip(" ._")
    if options.lowercase:
        name = name.lower()
    if name in {"", ".", ".."}:
        raise ValueError("Enter a name containing at least one valid character.")
    if len(name) > 180:
        raise ValueError("The normalized name is too long (maximum 180 characters).")
    return name


def normalize_suffix(value: str) -> str:
    """Return a filename suffix with one leading underscore and safe characters.

    A suffix is not a complete filename, so only a pasted extension by itself
    (for example ``.png``) is rejected; strings such as ``_lod0`` are kept.
    """
    suffix = str(value).strip()
    if suffix.casefold() in KNOWN_ASSET_EXTENSIONS:
        return ""
    extension = Path(suffix).suffix
    if extension.casefold() in KNOWN_ASSET_EXTENSIONS:
        suffix = suffix[:-len(extension)].rstrip()
    suffix = re.sub(r"\s+", "_", suffix)
    suffix = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", suffix)
    suffix = re.sub(r"[_-]+", "_", suffix).strip(" ._-")
    return f"_{suffix}" if suffix else ""


def apply_prefix(name: str, prefix: str) -> str:
    """Apply a prefix once, even if it is already present."""
    clean_prefix = prefix.strip()
    if not clean_prefix:
        return name
    if name.casefold().startswith(clean_prefix.casefold()):
        return name
    return f"{clean_prefix}{name}"


def build_asset_name(
    source_name: str,
    prefix: str = "",
    suffix: str = "",
    options: NamingOptions | None = None,
) -> str:
    normalized = normalize_asset_name(source_name, options)
    normalized = apply_prefix(normalized, prefix)
    clean_suffix = normalize_suffix(suffix)
    if clean_suffix and not normalized.casefold().endswith(clean_suffix.casefold()):
        normalized += clean_suffix
    if len(normalized) > 200:
        raise ValueError("The generated asset name is too long (maximum 200 characters).")
    return normalized


def texture_names(base_name: str, maps: list[dict], extension: str, options: NamingOptions | None = None) -> list[tuple[str, str]]:
    base = normalize_asset_name(base_name, options)
    ext = extension if extension.startswith(".") else f".{extension}"
    ext = ext.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
        raise ValueError("Choose a valid file extension.")
    result: list[tuple[str, str]] = []
    for item in maps:
        prefix = str(item.get("prefix", "")).strip()
        suffix = normalize_suffix(str(item.get("suffix", "")))
        map_name = str(item.get("name", "Texture map"))
        if not suffix:
            raise ValueError(f"Texture map '{map_name}' has an empty suffix.")
        named_base = base if not prefix or base.casefold().startswith(prefix.casefold()) else f"{prefix}{base}"
        generated = f"{named_base}{suffix}{ext}"
        if len(generated) > 240:
            raise ValueError(f"Generated texture filename is too long: {generated}")
        result.append((map_name, generated))
    return result


def split_filename(path: Path) -> tuple[str, str]:
    """Return stem and extension while preserving the actual file extension."""
    return path.stem, path.suffix


def build_texture_name(
    source: Path,
    mapping: dict,
    all_maps: list[dict],
    options: NamingOptions | None = None,
    base_name_override: str | None = None,
    leading_prefix: str | None = None,
    replace_prefixes: list[str] | tuple[str, ...] = (),
) -> Path:
    """Build a target path using a profile map token and optional row-specific name."""
    if base_name_override and base_name_override.strip():
        stem = normalize_asset_name(base_name_override, options)
    else:
        stem = normalize_asset_name(source.stem, options)
        # When a user reassigns a map, remove one known map suffix first so the
        # filename does not accumulate combinations such as _diff_ddn_spec.
        known_suffixes = sorted(
            {str(row.get("suffix", "")) for row in all_maps if row.get("suffix")},
            key=len,
            reverse=True,
        )
        for suffix in known_suffixes:
            if stem.casefold().endswith(suffix.casefold()):
                stem = stem[:-len(suffix)].rstrip("._-")
                break

    # The asset/category prefix is independent from the map-specific prefix.
    # Keep both idempotent so reassignment never duplicates an existing token.
    category_prefix = str(leading_prefix or "").strip() if leading_prefix is not None else None
    map_prefix = str(mapping.get("prefix", "")).strip() if mapping else ""
    suffix = normalize_suffix(str(mapping.get("suffix", ""))) if mapping else ""
    if category_prefix is not None:
        for old_prefix in sorted({str(value).strip() for value in replace_prefixes if str(value).strip()}, key=len, reverse=True):
            if stem.casefold().startswith(old_prefix.casefold()):
                stem = stem[len(old_prefix):]
                break
        if category_prefix and not stem.casefold().startswith(category_prefix.casefold()):
            stem = category_prefix + stem
    if map_prefix and not stem.casefold().startswith(map_prefix.casefold()):
        stem = map_prefix + stem
    if suffix and not stem.casefold().endswith(suffix.casefold()):
        stem += suffix
    if not stem:
        raise ValueError(f"Cannot generate a valid texture name for {source.name}")
    return source.with_name(stem + source.suffix)
