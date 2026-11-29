import tempfile
import unittest
from pathlib import Path

from PIL import Image

from chernozem_forge.services.texture_converter import TextureConverter, TextureConversionError


class TextureConverterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.converter = TextureConverter()

    def tearDown(self):
        self.temp.cleanup()

    def make_png(self, name="sample.png"):
        path = self.root / name
        Image.new("RGBA", (8, 8), (180, 90, 30, 128)).save(path, format="PNG")
        return path

    def test_png_to_tiff_creates_copy_and_preserves_source(self):
        source = self.make_png()
        preview = self.converter.preview([source], "TIFF")
        self.assertEqual(preview[0].status, "READY")
        result = self.converter.convert(preview, "TIFF")
        target = self.root / "sample.tif"
        self.assertTrue(source.exists())
        self.assertTrue(target.exists())
        self.assertEqual(result[0].status, "CONVERTED")
        with Image.open(target) as image:
            self.assertEqual(image.format, "TIFF")
            self.assertEqual(image.size, (8, 8))

    def test_existing_output_is_not_overwritten(self):
        source = self.make_png()
        target = self.root / "sample.tif"
        target.write_bytes(b"do not overwrite")
        preview = self.converter.preview([source], "TIFF")
        self.assertEqual(preview[0].status, "EXISTS")
        with self.assertRaises(TextureConversionError):
            self.converter.convert(preview, "TIFF")
        self.assertEqual(target.read_bytes(), b"do not overwrite")

    def test_multiple_sources_with_same_output_name_are_blocked(self):
        png = self.make_png("same.png")
        jpg = self.root / "same.jpg"
        Image.new("RGB", (8, 8), (10, 20, 30)).save(jpg, format="JPEG")
        preview = self.converter.preview([png, jpg], "TIFF")
        self.assertEqual({row.status for row in preview}, {"DUPLICATE"})

    def test_same_format_is_blocked(self):
        source = self.make_png()
        preview = self.converter.preview([source], "PNG")
        self.assertEqual(preview[0].status, "SAME_FORMAT")


if __name__ == "__main__":
    unittest.main()
