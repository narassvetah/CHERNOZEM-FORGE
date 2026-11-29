"""Small pure helpers for preserving texture-table selection across rebuilds."""

from collections.abc import Sequence


def resolve_selected_row_index(
    file_keys: Sequence[str], selected_key: str | None, previous_index: int
) -> int:
    """Return the row matching the selected file, with a safe index fallback.

    The key is preferred over the numeric row because previews can be rebuilt
    after edits, profile changes, or successful renames.
    """
    if not file_keys:
        return -1
    if selected_key is not None:
        try:
            return file_keys.index(selected_key)
        except ValueError:
            pass
    if previous_index < 0:
        return 0
    return min(previous_index, len(file_keys) - 1)


def resolve_right_click_selection(
    selected_rows: Sequence[int],
    row_count: int,
    target_row: int,
    anchor_row: int,
    modifier: str,
) -> tuple[set[int], int]:
    """Resolve right-click row selection semantics for the texture table.

    ``shift`` selects the inclusive anchor-to-target range, ``ctrl`` toggles
    the target row, and an unmodified right click selects the target unless
    it is already part of a multi-selection (in which case it is preserved).
    """
    if row_count <= 0 or target_row < 0 or target_row >= row_count:
        return set(), -1
    selected = {row for row in selected_rows if 0 <= row < row_count}
    if modifier == "shift":
        anchor = anchor_row if 0 <= anchor_row < row_count else target_row
        return set(range(min(anchor, target_row), max(anchor, target_row) + 1)), anchor
    if modifier == "ctrl":
        if target_row in selected:
            selected.remove(target_row)
        else:
            selected.add(target_row)
        return selected, target_row
    if target_row not in selected:
        return {target_row}, target_row
    return selected, target_row
