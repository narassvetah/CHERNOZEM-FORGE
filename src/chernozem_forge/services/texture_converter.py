from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps, UnidentifiedImageError


FORMAT_EXTENSIONS = {
    "TIFF": ".tif",
    "PNG": ".png",
    "JPEG": ".jpg",
    "BMP": ".bmp",
    "WEBP": ".webp",
    "TGA": ".tga",
}
SUPPORTED_INPUT_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".tga"}


@dataclass(frozen=True)
class ConversionItem:
    source: Path
    target: Path
    status: str
    message: str


class TextureConversionError(RuntimeError):
    pass


class TextureConverter:
    """Create converted copies of images; source textures are never modified."""

    @staticmethod
    def target_path(source: Path, target_format: str) -> Path:
        fmt = str(target_format).upper()
        if fmt not in FORMAT_EXTENSIONS:
            raise ValueError(f"Unsupported target format: {target_format}")
        return source.with_suffix(FORMAT_EXTENSIONS[fmt])

    def preview(self, sources: Iterable[Path], target_format: str) -> list[ConversionItem]:
        fmt = str(target_format).upper()
        if fmt not in FORMAT_EXTENSIONS:
            raise ValueError(f"Unsupported target format: {target_format}")
        rows = [(Path(source), self.target_path(Path(source), fmt)) for source in sources]
        target_counts: dict[str, int] = {}
        for _, target in rows:
            key = os.path.normcase(str(target.resolve(strict=False))).casefold()
            target_counts[key] = target_counts.get(key, 0) + 1
        result: list[ConversionItem] = []
        for source, target in rows:
            if not source.is_file():
                result.append(ConversionItem(source, target, "MISSING", "Source image does not exist."))
                continue
            if source.suffix.casefold() not in SUPPORTED_INPUT_EXTENSIONS:
                result.append(ConversionItem(source, target, "UNSUPPORTED", "This source format is not supported by the converter."))
                continue
            if source.resolve() == target.resolve(strict=False):
                result.append(ConversionItem(source, target, "SAME_FORMAT", "Source already uses the selected format."))
                continue
            key = os.path.normcase(str(target.resolve(strict=False))).casefold()
            if target_counts[key] > 1:
                result.append(ConversionItem(source, target, "DUPLICATE", "More than one source maps to this output file."))
                continue
            if target.exists():
                result.append(ConversionItem(source, target, "EXISTS", "Output file already exists; it will not be overwritten."))
                continue
            result.append(ConversionItem(source, target, "READY", "Ready to convert."))
        return result

    @staticmethod
    def _save_image(source: Path, temporary: Path, target_format: str) -> None:
        fmt = target_format.upper()
        try:
            with Image.open(source) as opened:
                image = ImageOps.exif_transpose(opened)
                image.load()
                if fmt == "JPEG":
                    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
                        rgba = image.convert("RGBA")
                        background = Image.new("RGB", rgba.size, (255, 255, 255))
                        background.paste(rgba, mask=rgba.getchannel("A"))
                        image = background
                    elif image.mode not in ("RGB", "L"):
                        image = image.convert("RGB")
                elif fmt == "BMP" and image.mode not in ("RGB", "L"):
                    image = image.convert("RGB")
                elif fmt in {"WEBP", "TGA", "PNG"} and image.mode == "CMYK":
                    image = image.convert("RGB")
                save_options = {}
                if fmt == "TIFF":
                    save_options["compression"] = "tiff_lzw"
                elif fmt == "WEBP":
                    save_options.update(quality=95, method=6)
                elif fmt == "JPEG":
                    save_options.update(quality=95, subsampling=0, optimize=True)
                image.save(temporary, format=fmt, **save_options)
        except (OSError, ValueError, UnidentifiedImageError) as exc:
            raise TextureConversionError(f"Could not convert {source.name}: {exc}") from exc

    def convert(self, items: list[ConversionItem], target_format: str) -> list[ConversionItem]:
        if not items:
            raise TextureConversionError("There are no conversion items.")
        blocked = [item for item in items if item.status != "READY"]
        if blocked:
            raise TextureConversionError("Resolve all blocked rows before converting: " + "; ".join(f"{row.source.name}: {row.message}" for row in blocked))
        fresh = self.preview([item.source for item in items], target_format)
        blocked = [item for item in fresh if item.status != "READY"]
        if blocked:
            raise TextureConversionError("The preview is no longer valid: " + "; ".join(f"{row.source.name}: {row.message}" for row in blocked))

        staged: list[tuple[Path, Path]] = []
        created: list[Path] = []
        try:
            # Write every output to a unique temporary file first. No final output
            # is created until all source conversions have completed successfully.
            for item in fresh:
                fd, temp_name = tempfile.mkstemp(prefix=".cf_convert_", suffix=item.target.suffix, dir=item.target.parent)
                os.close(fd)
                temporary = Path(temp_name)
                staged.append((temporary, item.target))
                self._save_image(item.source, temporary, target_format)
            for temporary, target in staged:
                if target.exists():
                    raise TextureConversionError(f"Output appeared during conversion and was not overwritten: {target}")
                temporary.rename(target)
                created.append(target)
        except Exception as exc:
            for temporary, _ in staged:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            for target in created:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            if isinstance(exc, TextureConversionError):
                raise
            raise TextureConversionError(str(exc)) from exc
        return [ConversionItem(item.source, item.target, "CONVERTED", "Converted copy created; source preserved.") for item in fresh]
