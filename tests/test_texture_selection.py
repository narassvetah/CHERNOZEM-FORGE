import unittest

from chernozem_forge.services.texture_selection import resolve_right_click_selection, resolve_selected_row_index


class TextureSelectionTests(unittest.TestCase):
    def test_preserves_the_same_file_when_row_indexes_are_rebuilt(self):
        keys = [f"file-{index}" for index in range(18)]
        self.assertEqual(resolve_selected_row_index(keys, "file-15", 0), 15)

    def test_follows_the_same_file_after_it_is_renamed(self):
        keys_after_rename = ["file-0", "file-1", "renamed-file-15", "file-16"]
        self.assertEqual(
            resolve_selected_row_index(keys_after_rename, "renamed-file-15", 15), 2
        )

    def test_falls_back_to_previous_row_if_selected_file_was_removed(self):
        self.assertEqual(
            resolve_selected_row_index(["a", "b", "c"], "missing", 2), 2
        )

    def test_uses_first_row_when_no_previous_selection_exists(self):
        self.assertEqual(resolve_selected_row_index(["a", "b"], None, -1), 0)

    def test_returns_minus_one_for_an_empty_table(self):
        self.assertEqual(resolve_selected_row_index([], None, 3), -1)


    def test_shift_right_click_selects_inclusive_range_from_anchor(self):
        selected, anchor = resolve_right_click_selection({1, 7}, 10, 5, 2, "shift")
        self.assertEqual(selected, {2, 3, 4, 5})
        self.assertEqual(anchor, 2)

    def test_ctrl_right_click_toggles_single_row_without_clearing_others(self):
        selected, anchor = resolve_right_click_selection({1, 3}, 10, 5, 1, "ctrl")
        self.assertEqual(selected, {1, 3, 5})
        self.assertEqual(anchor, 5)
        selected, _ = resolve_right_click_selection(selected, 10, 3, anchor, "ctrl")
        self.assertEqual(selected, {1, 5})
        selected, _ = resolve_right_click_selection({3}, 10, 3, 3, "ctrl")
        self.assertEqual(selected, set())

    def test_plain_right_click_preserves_existing_multi_selection_only_when_target_is_selected(self):
        selected, _ = resolve_right_click_selection({1, 3, 5}, 10, 3, 1, "plain")
        self.assertEqual(selected, {1, 3, 5})
        selected, _ = resolve_right_click_selection({1, 3, 5}, 10, 7, 1, "plain")
        self.assertEqual(selected, {7})


if __name__ == "__main__":
    unittest.main()
