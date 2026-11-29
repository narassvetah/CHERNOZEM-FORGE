import unittest
from chernozem_forge.services.naming import (
    NamingOptions, apply_prefix, build_asset_name, normalize_asset_name, normalize_suffix, texture_names,
)

class NamingTests(unittest.TestCase):
    def test_normalizes_spaces_and_repeated_separators(self):
        self.assertEqual(normalize_asset_name("  old   wooden__crate  "), "old_wooden_crate")

    def test_removes_invalid_windows_characters(self):
        self.assertEqual(normalize_asset_name('crate<bad>:name?.fbx'), "cratebadname")

    def test_removes_known_extensions_from_manual_names(self):
        self.assertEqual(normalize_asset_name("wood_crate.fbx.png"), "wood_crate")
        self.assertEqual(build_asset_name("SM_crate.tga", "SM_"), "SM_crate")

    def test_texture_name_replaces_old_map_suffix(self):
        from pathlib import Path
        from chernozem_forge.services.naming import build_texture_name
        maps = [{"name": "Albedo", "suffix": "_diff"}, {"name": "Normal", "suffix": "_ddn"}]
        self.assertEqual(build_texture_name(Path("wood_crate_diff.png"), maps[1], maps).name, "wood_crate_ddn.png")

    def test_optional_lowercase(self):
        options = NamingOptions(lowercase=True)
        self.assertEqual(normalize_asset_name("Wood_Crate", options), "wood_crate")

    def test_prefix_is_not_duplicated(self):
        self.assertEqual(apply_prefix("SM_crate", "SM_"), "SM_crate")
        self.assertEqual(build_asset_name("old_crate", "SM_"), "SM_old_crate")

    def test_suffix_and_texture_set(self):
        self.assertEqual(build_asset_name("crate", "SM_", "_damaged"), "SM_crate_damaged")
        maps = [
            {"name": "Diffuse", "suffix": "_diff"},
            {"name": "Normal", "suffix": "_ddn"},
        ]
        result = texture_names("old wooden crate", maps, ".tif")
        self.assertEqual([name for _, name in result], ["old_wooden_crate_diff.tif", "old_wooden_crate_ddn.tif"])

    def test_suffix_always_has_one_leading_underscore_and_does_not_keep_file_extensions(self):
        self.assertEqual(normalize_suffix("lod0"), "_lod0")
        self.assertEqual(normalize_suffix("__LOD0"), "_LOD0")
        self.assertEqual(normalize_suffix(".png"), "")
        self.assertEqual(normalize_suffix("_lod0.png"), "_lod0")
        self.assertEqual(normalize_suffix("_smoothness"), "_smoothness")

    def test_rejects_empty_names(self):
        with self.assertRaises(ValueError):
            normalize_asset_name("<>:\\")

    def test_texture_set_applies_profile_map_prefix_before_base_name(self):
        maps = [{"name": "Albedo", "prefix": "T_", "suffix": "_albedo"}]
        generated = texture_names("Wood", maps, ".png")
        self.assertEqual(generated, [("Albedo", "T_Wood_albedo.png")])

    def test_texture_assignment_preserves_real_source_extension(self):
        from pathlib import Path
        from chernozem_forge.services.naming import build_texture_name
        source = Path("wood_crate.png")
        mapping = {"name": "Normal", "prefix": "T_", "suffix": "ddn"}
        maps = [mapping, {"name": "Albedo", "prefix": "T_", "suffix": "diff"}]
        target = build_texture_name(source, mapping, maps, base_name_override="new_wood")
        self.assertEqual(target.name, "T_new_wood_ddn.png")

    def test_texture_set_does_not_duplicate_existing_map_prefix(self):
        maps = [{"name": "Normal", "prefix": "T_", "suffix": "_normal"}]
        generated = texture_names("T_Wood", maps, ".png")
        self.assertEqual(generated, [("Normal", "T_Wood_normal.png")])

    def test_texture_category_prefix_can_replace_an_existing_profile_prefix(self):
        from pathlib import Path
        from chernozem_forge.services.naming import build_texture_name
        maps = [{"name": "Albedo", "suffix": "_alb"}]
        target = build_texture_name(
            Path("TX_wood_alb.png"), maps[0], maps,
            leading_prefix="mesh_", replace_prefixes=["TX_", "mesh_"],
        )
        self.assertEqual(target.name, "mesh_wood_alb.png")

    def test_explicit_empty_prefix_removes_existing_profile_prefix(self):
        from pathlib import Path
        from chernozem_forge.services.naming import build_texture_name
        maps = [{"name": "Albedo", "suffix": "_alb"}]
        target = build_texture_name(
            Path("TX_wood_alb.png"), maps[0], maps,
            leading_prefix="", replace_prefixes=["TX_"],
        )
        self.assertEqual(target.name, "wood_alb.png")


if __name__ == "__main__":
    unittest.main()
