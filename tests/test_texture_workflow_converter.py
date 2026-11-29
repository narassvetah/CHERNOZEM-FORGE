import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from chernozem_forge.services.texture_workflow_converter import (
    TextureWorkflowConverter,
    TextureWorkflowError,
)


class TextureWorkflowConverterTests(unittest.TestCase):
    def test_roughness_to_specular_glossiness_uses_alpha_for_gloss(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            roughness = root / "wood_roughness.png"
            Image.fromarray(np.array([[0, 255]], dtype=np.uint8), "L").save(roughness)
            base = root / "wood_base.png"
            Image.fromarray(np.array([[[255, 0, 0], [0, 255, 0]]], dtype=np.uint8), "RGB").save(base)
            metallic = root / "wood_metallic.png"
            Image.fromarray(np.array([[255, 0]], dtype=np.uint8), "L").save(metallic)

            result = TextureWorkflowConverter().roughness_to_specular_glossiness(
                roughness, base, metallic
            )
            self.assertEqual(len(result.created), 1)
            with Image.open(result.created[0]) as output:
                pixels = np.asarray(output.convert("RGBA"))
            self.assertEqual(pixels[0, 0, 3], 255)
            self.assertEqual(pixels[0, 1, 3], 0)
            self.assertEqual(pixels[0, 0, :3].tolist(), [255, 0, 0])
            self.assertTrue(result.created[0].exists())
            self.assertTrue(roughness.exists())

    def test_normal_convention_conversion_inverts_green_channel(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "normal.png"
            Image.fromarray(np.array([[[64, 32, 192]]], dtype=np.uint8), "RGB").save(source)
            result = TextureWorkflowConverter().convert_normal_convention(
                source, "OpenGL", "DirectX"
            )
            with Image.open(result.created[0]) as output:
                pixel = np.asarray(output.convert("RGB"))[0, 0].tolist()
            self.assertEqual(pixel, [64, 223, 192])
            self.assertTrue(source.exists())

    def test_channel_packing_uses_rgba_order_and_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            red = root / "ao.png"
            blue = root / "metallic.png"
            Image.fromarray(np.array([[10, 20]], dtype=np.uint8), "L").save(red)
            Image.fromarray(np.array([[30, 40]], dtype=np.uint8), "L").save(blue)
            output = root / "detail_packed.png"
            result = TextureWorkflowConverter().pack_channels(
                {"R": red, "B": blue}, output
            )
            with Image.open(result.created[0]) as image:
                data = np.asarray(image.convert("RGBA"))
            self.assertEqual(data[0, 0].tolist(), [10, 0, 30, 255])

    def test_approximate_reverse_creates_metallic_and_roughness_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "wood_base.png"
            specgloss = root / "wood_specgloss.png"
            Image.fromarray(np.full((2, 2, 3), 128, dtype=np.uint8), "RGB").save(base)
            rgba = np.full((2, 2, 4), 128, dtype=np.uint8)
            Image.fromarray(rgba, "RGBA").save(specgloss)
            result = TextureWorkflowConverter().specular_glossiness_to_metallic_roughness(
                specgloss, base
            )
            self.assertTrue(result.approximate)
            self.assertEqual(len(result.created), 2)
            self.assertTrue(all(path.exists() for path in result.created))

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            roughness = root / "wood_roughness.png"
            Image.fromarray(np.zeros((1, 1), dtype=np.uint8), "L").save(roughness)
            existing = root / "wood_roughness_specgloss.png"
            existing.write_bytes(b"keep")
            with self.assertRaises(TextureWorkflowError):
                TextureWorkflowConverter().roughness_to_specular_glossiness(roughness)
            self.assertEqual(existing.read_bytes(), b"keep")


    def test_roughness_conversion_requires_base_color_and_metallic_as_a_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            roughness = root / "roughness.png"
            base = root / "base.png"
            Image.fromarray(np.zeros((1, 1), dtype=np.uint8), "L").save(roughness)
            Image.fromarray(np.zeros((1, 1, 3), dtype=np.uint8), "RGB").save(base)
            with self.assertRaises(TextureWorkflowError):
                TextureWorkflowConverter().roughness_to_specular_glossiness(
                    roughness, base_color_path=base, metallic_path=None
                )

    def test_normal_convention_conversion_preserves_alpha(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "normal_alpha.png"
            Image.fromarray(np.array([[[64, 32, 192, 77]]], dtype=np.uint8), "RGBA").save(source)
            result = TextureWorkflowConverter().convert_normal_convention(
                source, "DirectX", "OpenGL"
            )
            with Image.open(result.created[0]) as output:
                pixel = np.asarray(output.convert("RGBA"))[0, 0].tolist()
            self.assertEqual(pixel, [64, 223, 192, 77])

    def test_albedo_and_alpha_are_packed_into_rgba(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            albedo = root / "wood_diff.png"
            alpha = root / "wood_alpha.png"
            Image.fromarray(
                np.array([[[10, 20, 30], [40, 50, 60]]], dtype=np.uint8), "RGB"
            ).save(albedo)
            Image.fromarray(np.array([[0, 128]], dtype=np.uint8), "L").save(alpha)

            result = TextureWorkflowConverter().combine_albedo_alpha(albedo, alpha)
            self.assertEqual(result.created[0].name, "wood_alpha_diff.png")
            with Image.open(result.created[0]) as output:
                pixels = np.asarray(output.convert("RGBA"))
            self.assertEqual(pixels.tolist(), [[[10, 20, 30, 0], [40, 50, 60, 128]]])
            self.assertTrue(albedo.exists())
            self.assertTrue(alpha.exists())

    def test_albedo_alpha_requires_matching_dimensions_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            albedo = root / "albedo.png"
            alpha = root / "alpha.png"
            Image.new("RGB", (2, 2), (1, 2, 3)).save(albedo)
            Image.new("L", (3, 2), 128).save(alpha)
            with self.assertRaises(TextureWorkflowError):
                TextureWorkflowConverter().combine_albedo_alpha(albedo, alpha)

            Image.new("L", (2, 2), 128).save(alpha)
            target = root / "custom.png"
            target.write_bytes(b"keep existing output")
            with self.assertRaises(TextureWorkflowError):
                TextureWorkflowConverter().combine_albedo_alpha(albedo, alpha, target)
            self.assertEqual(target.read_bytes(), b"keep existing output")

    def test_normal_gloss_ddna_packs_normal_rgb_and_gloss_alpha(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            normal = root / "crate_ddn.png"
            gloss = root / "crate_gloss.png"
            Image.fromarray(
                np.array([[[64, 128, 240], [10, 20, 30]]], dtype=np.uint8), "RGB"
            ).save(normal)
            Image.fromarray(np.array([[255, 96]], dtype=np.uint8), "L").save(gloss)

            result = TextureWorkflowConverter().normal_gloss_to_ddna(normal, gloss)
            self.assertEqual(result.created[0].name, "crate_ddna.png")
            with Image.open(result.created[0]) as output:
                pixels = np.asarray(output.convert("RGBA"))
            self.assertEqual(pixels.tolist(), [[[64, 128, 240, 255], [10, 20, 30, 96]]])
            self.assertTrue(normal.exists())
            self.assertTrue(gloss.exists())

    def test_ddna_requires_matching_dimensions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            normal = root / "normal.png"
            gloss = root / "gloss.png"
            Image.new("RGB", (2, 2), (128, 128, 255)).save(normal)
            Image.new("L", (4, 2), 64).save(gloss)
            with self.assertRaises(TextureWorkflowError):
                TextureWorkflowConverter().normal_gloss_to_ddna(normal, gloss)


if __name__ == "__main__":
    unittest.main()
