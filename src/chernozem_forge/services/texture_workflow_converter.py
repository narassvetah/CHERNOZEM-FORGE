from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import numpy as np
from PIL import Image, UnidentifiedImageError


@dataclass(frozen=True)
class WorkflowResult:
    created: tuple[Path, ...]
    approximate: bool = False
    note: str = ""


class TextureWorkflowError(RuntimeError):
    pass


class TextureWorkflowConverter:
    """Profile-aware PBR and detail-map transforms that always create new files.

    Specular/Metallic conversion is mathematically underdetermined in reverse;
    the reverse workflow therefore uses a documented dielectric-F0 estimate.
    """

    @staticmethod
    def _load(path: Path, mode: str | None = None) -> np.ndarray:
        try:
            with Image.open(path) as image:
                image.load()
                if mode:
                    image = image.convert(mode)
                return np.asarray(image, dtype=np.uint8).copy()
        except (OSError, ValueError, UnidentifiedImageError) as exc:
            raise TextureWorkflowError(f"Could not read texture {path.name}: {exc}") from exc

    @staticmethod
    def _target(source: Path, tag: str, extension: str = ".png") -> Path:
        return source.with_name(f"{source.stem}_{tag}{extension}")

    @staticmethod
    def _check_distinct(paths: list[Path]) -> None:
        keys = [os.path.normcase(str(path.resolve(strict=False))).casefold() for path in paths]
        if len(set(keys)) != len(keys):
            raise TextureWorkflowError("Two workflow outputs resolve to the same file path.")
        existing = [path for path in paths if path.exists()]
        if existing:
            raise TextureWorkflowError(
                "Output file already exists and will not be overwritten: "
                + ", ".join(path.name for path in existing)
            )

    @staticmethod
    def _atomic_save(image: Image.Image, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=".cf_workflow_", suffix=target.suffix, dir=target.parent
        )
        os.close(fd)
        temporary = Path(temp_name)
        try:
            image.save(temporary, format="PNG", optimize=True)
            if target.exists():
                raise TextureWorkflowError(
                    f"Output appeared during processing and was not overwritten: {target.name}"
                )
            temporary.rename(target)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise

    @staticmethod
    def _same_size(*arrays: np.ndarray) -> tuple[int, int]:
        shapes = {array.shape[:2] for array in arrays}
        if len(shapes) != 1:
            raise TextureWorkflowError("All source maps must have identical pixel dimensions.")
        height, width = next(iter(shapes))
        return width, height

    def roughness_to_specular_glossiness(
        self,
        roughness_path: Path,
        base_color_path: Path | None = None,
        metallic_path: Path | None = None,
    ) -> WorkflowResult:
        """Convert Metallic/Roughness inputs to Specular/Glossiness RGBA.

        Base Color and Metallic are optional only for the dielectric case;
        without them the specular RGB is constant F0=0.04. Alpha stores glossiness.
        """
        roughness_path = Path(roughness_path)
        if bool(base_color_path) != bool(metallic_path):
            raise TextureWorkflowError(
                "Base Color and Metallic must be selected together, or both left empty for a dielectric F0=0.04 output."
            )
        roughness = self._load(roughness_path, "L")
        arrays = [roughness]
        base = None
        metallic = None
        if base_color_path:
            base = self._load(Path(base_color_path), "RGB")
            arrays.append(base)
        if metallic_path:
            metallic = self._load(Path(metallic_path), "L")
            arrays.append(metallic)
        self._same_size(*arrays)

        r = roughness.astype(np.float32) / 255.0
        if metallic is not None:
            m = metallic.astype(np.float32) / 255.0
        else:
            m = np.zeros_like(r)
        if base is not None:
            c = base.astype(np.float32) / 255.0
        else:
            c = np.full((*r.shape, 3), 0.5, dtype=np.float32)
        specular = 0.04 * (1.0 - m[..., None]) + c * m[..., None]
        glossiness = 1.0 - r
        rgba = np.dstack((np.clip(specular * 255.0, 0, 255), glossiness * 255.0)).astype(np.uint8)

        target = self._target(roughness_path, "specgloss")
        self._check_distinct([target])
        self._atomic_save(Image.fromarray(rgba, mode="RGBA"), target)
        note = "F0 uses 0.04 for dielectric reflectance; metallic pixels use Base Color." \
            if metallic is not None and base is not None else \
            "Dielectric approximation: specular RGB is F0=0.04; alpha stores inverted roughness."
        return WorkflowResult((target,), approximate=base is None or metallic is None, note=note)

    def specular_glossiness_to_metallic_roughness(
        self,
        specular_gloss_path: Path,
        base_color_path: Path,
    ) -> WorkflowResult:
        """Approximate reverse conversion; specular/metallic workflows are not invertible."""
        spec_path = Path(specular_gloss_path)
        spec_gloss = self._load(spec_path, "RGBA")
        base = self._load(Path(base_color_path), "RGB")
        self._same_size(spec_gloss, base)

        spec = spec_gloss[..., :3].astype(np.float32) / 255.0
        gloss = spec_gloss[..., 3].astype(np.float32) / 255.0
        color = base.astype(np.float32) / 255.0
        f0 = 0.04
        numerator = np.maximum(np.max(spec, axis=2) - f0, 0.0)
        denominator = np.maximum(np.max(color, axis=2) - f0, 1e-5)
        metallic = np.clip(numerator / denominator, 0.0, 1.0)
        roughness = 1.0 - gloss

        metallic_image = Image.fromarray(np.clip(metallic * 255.0, 0, 255).astype(np.uint8), "L")
        roughness_image = Image.fromarray(np.clip(roughness * 255.0, 0, 255).astype(np.uint8), "L")
        metallic_target = self._target(spec_path, "metallic")
        roughness_target = self._target(spec_path, "roughness")
        self._check_distinct([metallic_target, roughness_target])
        created: list[Path] = []
        try:
            self._atomic_save(metallic_image, metallic_target)
            created.append(metallic_target)
            self._atomic_save(roughness_image, roughness_target)
            created.append(roughness_target)
        except Exception:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        return WorkflowResult(
            (metallic_target, roughness_target),
            approximate=True,
            note="Metallic is estimated from Base Color and dielectric F0=0.04; review the result per material.",
        )

    def convert_normal_convention(
        self,
        source: Path,
        source_convention: str,
        target_convention: str,
    ) -> WorkflowResult:
        source = Path(source)
        source_convention = str(source_convention)
        target_convention = str(target_convention)
        if source_convention not in {"DirectX", "OpenGL"} or target_convention not in {"DirectX", "OpenGL"}:
            raise TextureWorkflowError("Normal convention must be DirectX or OpenGL.")
        image = self._load(source, "RGBA")
        if source_convention != target_convention:
            image[..., 1] = 255 - image[..., 1]
        tag = "normal_dx" if target_convention == "DirectX" else "normal_gl"
        target = self._target(source, tag)
        self._check_distinct([target])
        self._atomic_save(Image.fromarray(image, "RGBA"), target)
        return WorkflowResult((target,), note=f"Normal green channel converted to {target_convention} convention.")

    def pack_channels(
        self,
        channels: Mapping[str, Path | None],
        output_path: Path,
        size_reference: Path | None = None,
    ) -> WorkflowResult:
        """Pack grayscale maps into RGBA. Missing RGB channels default to black; A to white."""
        allowed = {"R", "G", "B", "A"}
        if not set(channels).issubset(allowed):
            raise TextureWorkflowError("Channel keys must be R, G, B or A.")
        loaded: dict[str, np.ndarray] = {}
        reference = Path(size_reference) if size_reference else None
        for channel, path in channels.items():
            if path:
                loaded[channel] = self._load(Path(path), "L")
                if reference is None:
                    reference = Path(path)
        if reference is None:
            raise TextureWorkflowError("Choose at least one source map to pack.")
        reference_image = self._load(reference, "L")
        shape = reference_image.shape
        for channel, array in loaded.items():
            if array.shape != shape:
                raise TextureWorkflowError(f"Channel {channel} does not match the reference dimensions.")

        defaults = {"R": 0, "G": 0, "B": 0, "A": 255}
        rgba = np.empty((*shape, 4), dtype=np.uint8)
        for index, channel in enumerate(("R", "G", "B", "A")):
            rgba[..., index] = loaded[channel] if channel in loaded else defaults[channel]
        target = Path(output_path)
        if target.suffix.casefold() != ".png":
            target = target.with_suffix(".png")
        self._check_distinct([target])
        self._atomic_save(Image.fromarray(rgba, "RGBA"), target)
        return WorkflowResult((target,), note="Packed channels: R/G/B default to black, A defaults to white when left empty.")

    def combine_albedo_alpha(
        self,
        albedo_path: Path,
        alpha_path: Path,
        output_path: Path | None = None,
    ) -> WorkflowResult:
        """Combine an RGB Albedo/Diffuse image with a grayscale alpha mask."""
        albedo_path = Path(albedo_path)
        alpha_path = Path(alpha_path)
        albedo = self._load(albedo_path, "RGB")
        alpha = self._load(alpha_path, "L")
        self._same_size(albedo, alpha)
        rgba = np.dstack((albedo, alpha)).astype(np.uint8, copy=False)
        albedo_stem = albedo_path.stem
        for known_suffix in ("_diff", "_alb"):
            if albedo_stem.casefold().endswith(known_suffix):
                albedo_stem = albedo_stem[:-len(known_suffix)]
                break
        default_target = albedo_path.with_name(f"{albedo_stem}_alpha_diff.png")
        target = Path(output_path) if output_path else default_target
        if target.suffix.casefold() != ".png":
            target = target.with_suffix(".png")
        self._check_distinct([target])
        self._atomic_save(Image.fromarray(rgba, "RGBA"), target)
        return WorkflowResult(
            (target,),
            note=(
                "Albedo RGB and the supplied grayscale alpha mask were packed into RGBA. "
                "The image stores alpha values only; choose Opacity, Coverage or another "
                "alpha interpretation in the target material/import settings."
            ),
        )

    def normal_gloss_to_ddna(
        self,
        normal_path: Path,
        gloss_path: Path,
        output_path: Path | None = None,
    ) -> WorkflowResult:
        """Pack a tangent-space normal map into RGB and glossiness into alpha."""
        normal_path = Path(normal_path)
        gloss_path = Path(gloss_path)
        normal = self._load(normal_path, "RGB")
        gloss = self._load(gloss_path, "L")
        self._same_size(normal, gloss)
        rgba = np.dstack((normal, gloss)).astype(np.uint8, copy=False)

        # CRYENGINE's conventional normal-with-gloss suffix is _ddna.
        base_stem = normal_path.stem
        if base_stem.casefold().endswith("_ddn"):
            base_stem = base_stem[:-4]
        default_target = normal_path.with_name(f"{base_stem}_ddna.png")
        target = Path(output_path) if output_path else default_target
        if target.suffix.casefold() != ".png":
            target = target.with_suffix(".png")
        self._check_distinct([target])
        self._atomic_save(Image.fromarray(rgba, "RGBA"), target)
        return WorkflowResult(
            (target,),
            note=(
                "Normal RGB and Glossiness Alpha were packed into a CRYENGINE DDNA-style RGBA image. "
                "This output is PNG; use the target CRYENGINE texture compiler/import pipeline "
                "to create the final runtime texture."
            ),
        )

