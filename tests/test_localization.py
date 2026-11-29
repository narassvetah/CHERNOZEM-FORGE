import json
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = PROJECT_ROOT / "src" / "chernozem_forge"
LOCALE_DIR = PACKAGE_ROOT / "resources" / "i18n"
EXPECTED = {
    "en", "sv", "ja", "es", "ca", "eu", "gl", "cs", "nl", "fy",
    "tr", "it", "da", "de", "fr", "fi", "et", "lv", "pl", "ru",
    "be", "uk", "zh_CN", "zh_TW", "ko", "ur_PK", "hi_IN", "pt_BR",
    "en_CA", "fr_CA", "sr", "sr_Latn", "kk",
}
REQUIRED_KEYS = {
    "Texture Naming", "Map Conversion", "Assets", "Naming Presets", "Settings", "About",
    "Documentation", "Help", "File format", "Map workflows",
    "Saved suffixes", "Save suffix", "From row", "To row", "Apply to range", "Apply suffix",
    "General settings", "Prefix", "Map", "Albedo (RGB) + Alpha Mask → RGBA",
    "Normal Map (RGB) + Gloss (Alpha) → CRYENGINE DDNA", "CryTIF alpha preset",
    "MAP", "TEXTURE NAME", "NEW TEXTURE NAME",
    "Drag the divider to resize the texture list.",
    "Enable or disable the displayed category prefix for this texture.",
    "No texture prefix is configured in the active profile.",
    "TEXTURE NAME", "NEW TEXTURE NAME", "Metallic map", "Roughness map",
    "Source normal convention", "Target normal convention", "e.g. old_wooden_crate",
}


class LocalizationTests(unittest.TestCase):
    def test_all_expected_locale_files_exist_and_are_valid_json(self):
        self.assertEqual({path.stem for path in LOCALE_DIR.glob("*.json")}, EXPECTED)
        for code in EXPECTED:
            data = json.loads((LOCALE_DIR / f"{code}.json").read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, code)

    def test_locale_registry_matches_resource_files(self):
        import ast

        source = (PACKAGE_ROOT / "services" / "i18n.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        assignment = next(
            node for node in tree.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "SUPPORTED_LANGUAGES"
        )
        supported = ast.literal_eval(assignment.value)
        self.assertEqual(set(supported), EXPECTED)

    def test_every_locale_accounts_for_the_complete_canonical_key_set(self):
        english = json.loads((LOCALE_DIR / "en.json").read_text(encoding="utf-8"))
        russian = json.loads((LOCALE_DIR / "ru.json").read_text(encoding="utf-8"))
        canonical = set(english) | set(russian)
        self.assertGreaterEqual(len(canonical), 390)
        for code in EXPECTED:
            data = json.loads((LOCALE_DIR / f"{code}.json").read_text(encoding="utf-8"))
            fallbacks = set(data.pop("__fallback_to_english__", []))
            self.assertEqual(set(data) | fallbacks, canonical, code)
            self.assertFalse(fallbacks - canonical, code)
            self.assertFalse((set(data) & fallbacks), code)
            if code in {"en", "ru"}:
                self.assertFalse(fallbacks, code)
        self.assertTrue(REQUIRED_KEYS.issubset(set(english)))
        self.assertTrue(REQUIRED_KEYS.issubset(set(russian)))

    def test_every_literal_translation_call_has_a_russian_source_entry(self):
        import ast

        canonical = json.loads((LOCALE_DIR / "ru.json").read_text(encoding="utf-8"))
        package = PACKAGE_ROOT
        for path in package.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == "t" and node.args):
                    continue
                argument = node.args[0]
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                    self.assertIn(argument.value, canonical, f"{path}:{node.lineno}")

    def test_locale_fallback_is_explicit_and_does_not_use_russian_as_a_fallback(self):
        source = (PACKAGE_ROOT / "services" / "i18n.py").read_text(encoding="utf-8")
        self.assertIn("__fallback_to_english__", source)
        self.assertIn("_canonical_key", source)
        self.assertIn('english = _TRANSLATIONS.get("en", {}).get(source)', source)

    def test_common_ui_helpers_translate_dynamic_controls_at_creation(self):
        source = (PACKAGE_ROOT / "ui" / "common.py").read_text(encoding="utf-8")
        self.assertIn("from chernozem_forge.services.i18n import t", source)
        self.assertIn("QLabel(t(text).upper())", source)
        self.assertIn("QLabel(t(text))", source)
        self.assertIn("QPushButton(t(text), parent)", source)

    def test_kazakh_language_is_registered_and_has_native_ui_translations(self):
        import ast

        source = (PACKAGE_ROOT / "services" / "i18n.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        assignment = next(
            node for node in tree.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "SUPPORTED_LANGUAGES"
        )
        supported = ast.literal_eval(assignment.value)
        self.assertEqual(supported["kk"], "Қазақ тілі")
        data = json.loads((LOCALE_DIR / "kk.json").read_text(encoding="utf-8"))
        self.assertEqual(data["Texture Naming"], "Текстураларды атау")
        self.assertEqual(data["Settings"], "Баптаулар")
        self.assertEqual(data["PREFIX"], "ПРЕФИКС")
        self.assertEqual(data["TEXTURE NAME"], "ТЕКСТУРА АТАУЫ")
        self.assertIn("__fallback_to_english__", data)

    def test_locale_json_files_have_no_duplicate_keys(self):
        def reject_duplicates(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise AssertionError(f"Duplicate JSON key: {key}")
                result[key] = value
            return result

        for path in LOCALE_DIR.glob("*.json"):
            json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)

    def test_shared_ui_helper_text_has_english_and_russian_source_entries(self):
        import ast

        canonical = json.loads((LOCALE_DIR / "ru.json").read_text(encoding="utf-8"))
        helper_names = {"action_button", "title", "subtle", "eyebrow"}
        for path in PACKAGE_ROOT.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id in helper_names and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str) and node.args[0].value):
                    self.assertIn(node.args[0].value, canonical, f"{path}:{node.lineno}")

    def test_literal_qt_widget_labels_have_source_translations(self):
        import ast

        canonical = json.loads((LOCALE_DIR / "ru.json").read_text(encoding="utf-8"))
        constructors = {"QLabel", "QCheckBox", "QPushButton", "QGroupBox", "QTableWidgetItem"}
        setters = {"setPlaceholderText", "setToolTip", "setWindowTitle", "setText", "setTitle"}
        intentionally_literal = {"CHERNOZEM FORGE", "CHERNOZEM", "FORGE", "/", "—", "●"}
        for path in (PACKAGE_ROOT / "ui").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not node.args:
                    continue
                label = None
                if isinstance(node.func, ast.Name) and node.func.id in constructors:
                    label = node.args[0]
                elif isinstance(node.func, ast.Attribute) and node.func.attr in setters:
                    label = node.args[0]
                if isinstance(label, ast.Constant) and isinstance(label.value, str):
                    value = label.value
                    if value.strip() and value not in intentionally_literal:
                        self.assertIn(value, canonical, f"{path}:{node.lineno}")

    def test_serbian_script_labels_are_explicit(self):
        import ast

        source = (PACKAGE_ROOT / "services" / "i18n.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        assignment = next(
            node for node in tree.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "SUPPORTED_LANGUAGES"
        )
        supported = ast.literal_eval(assignment.value)
        self.assertEqual(supported["sr"], "Српски (ћирилица)")
        self.assertEqual(supported["sr_Latn"], "Srpski (latinica)")

    def test_legacy_marketing_tagline_is_removed(self):
        for path in LOCALE_DIR.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertNotIn("Crafted with Precision. Built for Worlds.", data)


if __name__ == "__main__":
    unittest.main()
