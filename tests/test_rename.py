import tempfile
import unittest
from pathlib import Path
from chernozem_forge.services.rename_service import RenameError, RenameService

class RenameTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.service = RenameService(self.root / "journal.json")

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_apply_and_undo_single_file(self):
        source = self.write("old_crate.fbx", "mesh-data")
        target = self.root / "SM_old_crate.fbx"
        preview = self.service.preview([(source, target)])
        self.assertEqual(preview[0].status, "READY")
        self.service.apply(preview)
        self.assertFalse(source.exists())
        self.assertEqual(target.read_text(encoding="utf-8"), "mesh-data")
        self.service.undo_last()
        self.assertTrue(source.exists())
        self.assertFalse(target.exists())

    def test_copy_keeps_source_and_undo_removes_created_copy(self):
        source = self.write("roughness_old.tif", "texture-data")
        target = self.root / "T_roughness_new.tif"
        preview = self.service.preview([(source, target)])
        operation = self.service.copy(preview)
        self.assertEqual(operation["operation_type"], "copy")
        self.assertTrue(source.exists())
        self.assertTrue(target.exists())
        self.assertEqual(target.read_text(encoding="utf-8"), "texture-data")
        self.service.undo_last()
        self.assertTrue(source.exists())
        self.assertFalse(target.exists())

    def test_copy_undo_refuses_modified_copy(self):
        source = self.write("original.png", "source")
        target = self.root / "renamed.png"
        self.service.copy(self.service.preview([(source, target)]))
        target.write_text("externally modified", encoding="utf-8")
        with self.assertRaises(RenameError):
            self.service.undo_last()
        self.assertTrue(source.exists())
        self.assertTrue(target.exists())

    def test_existing_target_is_blocked(self):
        source = self.write("a.fbx", "A")
        target = self.write("b.fbx", "B")
        preview = self.service.preview([(source, target)])
        self.assertEqual(preview[0].status, "EXISTS")
        with self.assertRaises(RenameError):
            self.service.apply(preview)
        self.assertEqual(source.read_text(), "A")
        self.assertEqual(target.read_text(), "B")

    def test_swap_and_undo_cycle(self):
        a = self.write("a.txt", "AAA")
        b = self.write("b.txt", "BBB")
        preview = self.service.preview([(a, b), (b, a)])
        self.assertTrue(all(row.status == "READY" for row in preview), [row.status for row in preview])
        self.service.apply(preview)
        self.assertEqual(a.read_text(), "BBB")
        self.assertEqual(b.read_text(), "AAA")
        self.service.undo_last()
        self.assertEqual(a.read_text(), "AAA")
        self.assertEqual(b.read_text(), "BBB")

    def test_undo_refuses_modified_file(self):
        source = self.write("raw.bin", "before")
        target = self.root / "renamed.bin"
        self.service.apply(self.service.preview([(source, target)]))
        target.write_text("externally modified", encoding="utf-8")
        with self.assertRaises(RenameError):
            self.service.undo_last()
        self.assertTrue(target.exists())

    def test_apply_rechecks_target_after_preview(self):
        source = self.write("source.dat", "source")
        target = self.root / "target.dat"
        preview = self.service.preview([(source, target)])
        target.write_text("external", encoding="utf-8")
        with self.assertRaises(RenameError):
            self.service.apply(preview)
        self.assertEqual(source.read_text(), "source")
        self.assertEqual(target.read_text(), "external")

    def test_no_full_log_still_keeps_latest_undo_record(self):
        first = self.write("first.txt", "1")
        self.service.apply(self.service.preview([(first, self.root / "one.txt")]), write_log=True)
        second = self.write("second.txt", "2")
        self.service.apply(self.service.preview([(second, self.root / "two.txt")]), write_log=False)
        self.assertEqual(len(self.service.history()), 1)
        self.service.undo_last()
        self.assertTrue(second.exists())

    def test_duplicate_destinations_are_blocked(self):
        a = self.write("a.txt", "A")
        b = self.write("b.txt", "B")
        target = self.root / "same.txt"
        preview = self.service.preview([(a, target), (b, target)])
        self.assertEqual({row.status for row in preview}, {"DUPLICATE"})

if __name__ == "__main__":
    unittest.main()
