from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "chernozem_forge"


class SupportAndPhraseAssetsTests(unittest.TestCase):
    def test_support_localization_keys_exist_in_english_and_russian(self):
        keys = {
            "Support", "SUPPORT THE FORGE", "SUPPORT PLATFORMS", "CONTACT",
            "Support CHERNOZEM FORGE", "For questions, feedback and collaboration.",
        }
        for locale in ("en", "ru"):
            data = json.loads((SRC / "resources" / "i18n" / f"{locale}.json").read_text(encoding="utf-8"))
            self.assertTrue(keys.issubset(data.keys()))

    def test_all_other_locales_have_explicit_support_fallbacks(self):
        keys = {
            "Support", "SUPPORT THE FORGE", "SUPPORT PLATFORMS", "CONTACT",
            "Support CHERNOZEM FORGE", "For questions, feedback and collaboration.",
        }
        for path in (SRC / "resources" / "i18n").glob("*.json"):
            if path.stem in {"en", "ru"}:
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(keys.issubset(set(data.get("__fallback_to_english__", []))), path.stem)

    def test_support_content_is_in_about_and_not_a_sidebar_item(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        about = (SRC / "ui" / "pages" / "about_page.py").read_text(encoding="utf-8")
        self.assertNotIn('("support", "Support")', navigation)
        for marker in ("AboutSupportBoosty", "AboutSupportDonations", "AboutSupportPatreon", "SocialEmail"):
            self.assertIn(marker, about)

    def test_profiles_are_part_of_settings_navigation(self):
        navigation = (SRC / "ui" / "navigation.py").read_text(encoding="utf-8")
        settings = (SRC / "ui" / "pages" / "settings_page.py").read_text(encoding="utf-8")
        self.assertNotIn('("naming_presets", "Naming Presets")', navigation)
        self.assertIn("PresetsPage", settings)
        self.assertIn('self.tabs.addTab(self.profiles_page, t("Naming Presets"))', settings)


if __name__ == "__main__":
    unittest.main()
