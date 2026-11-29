from __future__ import annotations


def inclusive_row_indices(start_row: int, end_row: int, item_count: int) -> range:
    """Return zero-based indices for an inclusive, one-based row interval.

    Values are clamped to the available row count. An empty collection or an
    inverted interval returns an empty range rather than applying unpredictably.
    """
    if item_count <= 0:
        return range(0)
    start = max(1, min(int(start_row), item_count))
    end = max(1, min(int(end_row), item_count))
    if start > end:
        return range(0)
    return range(start - 1, end)
