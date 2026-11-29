import tempfile
import unittest
from pathlib import Path
from chernozem_forge.services.profile_store import ProfileError, ProfileStore

class ProfileTests(unittest.TestCase):
    def test_seed_profiles_and_save_custom(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            names = {item["name"] for item in store.list_profiles()}
            self.assertEqual(names, {"CRYENGINE", "UnrealEngine", "Godot", "Unity", "UNIGINE"})
            self.assertTrue(all(store.get(name)["built_in"] for name in names))
            profile = store.save({"name": "Test Project", "engine_target": "Test", "categories": [{"name": "Mesh", "prefix": "SM_"}], "texture_maps": []})
            self.assertEqual(store.get("Test Project")["categories"][0]["prefix"], "SM_")
            self.assertEqual(profile["name"], "Test Project")

    def test_builtin_profiles_are_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            with self.assertRaises(ProfileError):
                store.save({"name": "CRYENGINE", "categories": [], "texture_maps": []})
            with self.assertRaises(ProfileError):
                store.save({"name": "Renamed Engine", "categories": [], "texture_maps": []}, previous_name="Unity")
            with self.assertRaises(ProfileError):
                store.delete("Godot")
            with self.assertRaises(ProfileError):
                store.delete("UNIGINE")

    def test_builtin_profiles_are_reset_from_app_resources(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            store = ProfileStore(directory)
            (directory / "Unity.json").write_text('{"name":"Unity","categories":[],"texture_maps":[]}', encoding="utf-8")
            store = ProfileStore(directory)
            texture = next(row for row in store.get("Unity")["categories"] if row["name"] == "Textures")
            self.assertEqual(texture["prefix"], "TX_")

    def test_retired_starter_profiles_are_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for filename in ("OUTSIDE.json", "Default.json", "Custom_Project.json", "CRYENGINE_GameSDK.json"):
                (directory / filename).write_text("{}", encoding="utf-8")
            store = ProfileStore(directory)
            names = {item["name"] for item in store.list_profiles()}
            self.assertNotIn("OUTSIDE", names)
            self.assertNotIn("Default", names)
            self.assertNotIn("Custom Project", names)
            self.assertNotIn("CRYENGINE GameSDK", names)

    def test_retired_profile_names_cannot_be_recreated(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            with self.assertRaises(ProfileError):
                store.save({"name": "OUTSIDE", "categories": [], "texture_maps": []})
            with self.assertRaises(ProfileError):
                store.save({"name": "Custom Project", "categories": [], "texture_maps": []})

    def test_cryengine_static_mesh_entity_uses_sme_prefix(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            profile = store.get("CRYENGINE")
            category = next(
                row for row in profile["categories"]
                if row["name"] == "Static Mesh Entity"
            )
            self.assertEqual(category["prefix"], "SME_")

    def test_texture_category_has_tx_prefix_in_all_builtins(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            for name in ("CRYENGINE", "UnrealEngine", "Godot", "Unity", "UNIGINE"):
                profile = store.get(name)
                texture_row = next(row for row in profile["categories"] if row["name"] == "Textures")
                self.assertEqual(texture_row["prefix"], "TX_")

    def test_unigine_profile_uses_documented_texture_postfixes_and_defaults(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            profile = store.get("UNIGINE")
            suffixes = {row["name"]: row["suffix"] for row in profile["texture_maps"]}
            self.assertEqual(suffixes["Albedo"], "_alb")
            self.assertEqual(suffixes["Shading (Metalness / Roughness / Specular / Microfiber)"], "_sh")
            self.assertEqual(suffixes["Normal Map"], "_n")
            self.assertEqual(suffixes["Ambient Occlusion"], "_a")
            self.assertEqual(suffixes["IES Profile"], "_ies")
            self.assertEqual(set(suffixes.values()), {
                "_alb", "_d", "_sh", "_s", "_n", "_nrgb", "_a", "_h",
                "_l", "_e", "_m", "_c", "_vp", "_v", "_ies",
            })
            self.assertEqual(profile["texture_workflows"], {
                "normal_convention": "DirectX",
                "pbr_workflow": "Metallic-Roughness",
                "packed_layout": "Custom",
            })
            self.assertTrue(profile["built_in"])
            self.assertIn(".texture", profile["description"])

    def test_duplicate_categories_are_rejected(self):
        with self.assertRaises(ProfileError):
            ProfileStore.validate({"name": "x", "categories": [{"name": "Mesh", "prefix": "A_"}, {"name": "mesh", "prefix": "B_"}], "texture_maps": []})

    def test_invalid_suffix_rejected(self):
        with self.assertRaises(ProfileError):
            ProfileStore.validate({"name": "x", "categories": [], "texture_maps": [{"name": "Bad", "suffix": ".tif"}]})
    def test_copy_builtin_profile_uses_title_copy_and_preserves_rules(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(Path(directory))
            copied = store.clone_as_copy("CRYENGINE")
            self.assertEqual(copied["name"], "CRYENGINE - Copy")
            self.assertFalse(copied["built_in"])
            self.assertEqual(copied["categories"], store.get("CRYENGINE")["categories"])
            self.assertEqual(copied["texture_maps"], store.get("CRYENGINE")["texture_maps"])
            self.assertEqual(copied["texture_workflows"], store.get("CRYENGINE")["texture_workflows"])
            second = store.clone_as_copy("CRYENGINE")
            self.assertEqual(second["name"], "CRYENGINE - Copy 2")


    def test_builtin_descriptions_include_english_target_engine_versions(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp))
            expected = {
                "UnrealEngine": "Target engine versions: Unreal Engine 4.27 and 5.0–5.8.",
                "Unity": "Target engine versions: Unity 2021.3 LTS, 2022.3 LTS, and Unity 6.x",
                "Godot": "Target engine versions: Godot 3.x and Godot 4.x",
                "CRYENGINE": "Target engine versions: CRYENGINE 5.0.0–5.7 LTS, including 5.7.1.",
                "UNIGINE": "Target engine versions: UNIGINE 2.x (reference SDK: 2.22).",
            }
            for name, phrase in expected.items():
                description = store.get(name)["description"]
                self.assertIn(phrase, description)
                self.assertIn("not a guarantee of SDK or asset-format compatibility", description)

    def test_unigine_asset_categories_include_requested_prefix_scheme_without_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = ProfileStore(Path(temp)).get("UNIGINE")
            prefixes = {row["name"]: row["prefix"] for row in profile["categories"]}
            expected = {
                "Static Mesh": "mesh_",
                "Skinned Mesh": "skin_",
                "Material": "mat_",
                "Animation": "anim_",
                "Skeleton": "skel_",
                "World / Scene": "world_",
                "Visual Effects": "vfx_",
                "Sound Effects": "sfx_",
            }
            for name, prefix in expected.items():
                self.assertEqual(prefixes[name], prefix)
            self.assertEqual(len(prefixes), len(profile["categories"]))
            self.assertEqual(prefixes["Textures"], "TX_")


if __name__ == "__main__":
    unittest.main()
