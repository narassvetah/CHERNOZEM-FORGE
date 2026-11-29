import tempfile
import unittest
from pathlib import Path
from chernozem_forge.services.settings_store import SettingsStore

class SettingsTests(unittest.TestCase):
    def test_settings_persist_and_keep_defaults(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            store = SettingsStore(path)
            store.save({"lowercase": True, "theme": "High Contrast Graphite"})
            loaded = SettingsStore(path)
            self.assertTrue(loaded.values["lowercase"])
            self.assertEqual(loaded.values["theme"], "High Contrast Graphite")
            self.assertTrue(loaded.values["confirm_before_rename"])

    def test_saved_suffixes_are_normalized_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            store = SettingsStore(path)
            store.save({"saved_suffixes": ["lod0", "_LOD0", ".png", "damaged"]})
            loaded = SettingsStore(path)
            self.assertEqual(loaded.values["saved_suffixes"], ["_lod0", "_damaged"])

    def test_language_defaults_to_russian_and_persists(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            store = SettingsStore(path)
            self.assertEqual(store.values["language"], "ru")
            store.save({"language": "en"})
            loaded = SettingsStore(path)
            self.assertEqual(loaded.values["language"], "en")

if __name__ == "__main__":
    unittest.main()
