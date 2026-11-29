import unittest

from chernozem_forge.services.row_range import inclusive_row_indices


class InclusiveRowRangeTests(unittest.TestCase):
    def test_selects_both_endpoints_using_one_based_row_numbers(self):
        self.assertEqual(list(inclusive_row_indices(12, 18, 30)), list(range(11, 18)))

    def test_clamps_range_to_available_rows(self):
        self.assertEqual(list(inclusive_row_indices(4, 40, 10)), [3, 4, 5, 6, 7, 8, 9])

    def test_empty_or_inverted_ranges_select_nothing(self):
        self.assertEqual(list(inclusive_row_indices(1, 5, 0)), [])
        self.assertEqual(list(inclusive_row_indices(8, 3, 10)), [])

    def test_rows_are_clamped_to_first_and_last_items(self):
        self.assertEqual(list(inclusive_row_indices(-5, 99, 3)), [0, 1, 2])


if __name__ == "__main__":
    unittest.main()
