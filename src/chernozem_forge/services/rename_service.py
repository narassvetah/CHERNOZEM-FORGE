from __future__ import annotations

import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from chernozem_forge.services.json_store import read_json, write_json_atomic


@dataclass(frozen=True)
class RenameItem:
    source: Path
    target: Path
    status: str
    message: str = ""

    @property
    def can_apply(self) -> bool:
        return self.status in {"READY", "UNCHANGED"}


class RenameError(RuntimeError):
    pass


def _identity(path: Path) -> str:
    # casefold keeps preview validation consistent with Windows filesystems,
    # even when unit tests run on a case-sensitive host.
    return os.path.normcase(str(path.resolve(strict=False))).casefold()


class RenameService:
    def __init__(self, journal_path: Path) -> None:
        self.journal_path = journal_path
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)

    def preview(self, pairs: Iterable[tuple[Path, Path]]) -> list[RenameItem]:
        raw = [(Path(source), Path(target)) for source, target in pairs]
        source_ids = {_identity(source) for source, _ in raw}
        target_counts: dict[str, int] = {}
        for _, target in raw:
            target_counts[_identity(target)] = target_counts.get(_identity(target), 0) + 1
        result: list[RenameItem] = []
        for source, target in raw:
            if not source.exists() or not source.is_file():
                result.append(RenameItem(source, target, "MISSING", "Source file does not exist."))
                continue
            if source.parent.resolve() != target.parent.resolve():
                result.append(RenameItem(source, target, "UNSAFE", "This tool only renames files within their current folder."))
                continue
            if target_counts[_identity(target)] > 1:
                result.append(RenameItem(source, target, "DUPLICATE", "More than one source maps to this target name."))
                continue
            if source.name == target.name:
                result.append(RenameItem(source, target, "UNCHANGED", "Name is already correct."))
                continue
            if target.exists() and _identity(target) not in source_ids:
                result.append(RenameItem(source, target, "EXISTS", "Target already exists and is not part of this rename batch."))
                continue
            result.append(RenameItem(source, target, "READY", "Ready to rename."))
        return result

    def apply(self, items: list[RenameItem], write_log: bool = True) -> dict:
        if any(item.status not in {"READY", "UNCHANGED"} for item in items):
            raise RenameError("The preview contains blocked items. Resolve all conflicts before applying.")
        # Recheck immediately before execution; a file or target may have changed
        # after the user reviewed the preview.
        fresh = self.preview([(item.source, item.target) for item in items])
        invalid = [item for item in fresh if item.status not in {"READY", "UNCHANGED"}]
        if invalid:
            raise RenameError("The preview is no longer valid: " + "; ".join(f"{item.source.name}: {item.message}" for item in invalid))
        actionable = [item for item in fresh if item.status == "READY"]
        if not actionable:
            raise RenameError("There are no file changes to apply.")
        operation_id = str(uuid.uuid4())
        executed = self._transaction([(item.source, item.target) for item in actionable])
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entries = []
        for source, target in executed:
            stat = target.stat()
            entries.append({
                "source": str(source),
                "target": str(target),
                "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
                "device": getattr(stat, "st_dev", None),
                "file_id": getattr(stat, "st_ino", None),
            })
        operation = {
            "id": operation_id,
            "timestamp": timestamp,
            "status": "applied",
            "entries": entries,
            "write_log": bool(write_log),
        }
        try:
            journal = read_json(self.journal_path, {"operations": []})
            if not isinstance(journal, dict) or not isinstance(journal.get("operations"), list):
                journal = {"operations": []}
            if write_log:
                journal["operations"].append(operation)
            else:
                # Keep the current transaction for undo, but do not retain a full history.
                journal["operations"] = [operation]
            write_json_atomic(self.journal_path, journal)
        except Exception as exc:
            # Do not leave changed filenames without their undo record.
            try:
                self._transaction([(Path(row["target"]), Path(row["source"])) for row in entries])
            except Exception as rollback_exc:
                raise RenameError(f"Could not write the operation journal ({exc}) and automatic rollback failed ({rollback_exc}).") from exc
            raise RenameError(f"Could not write the operation journal; file changes were rolled back: {exc}") from exc
        return operation

    def copy(self, items: list[RenameItem], write_log: bool = True) -> dict:
        """Create renamed copies while preserving the original source files."""
        if any(item.status not in {"READY", "UNCHANGED"} for item in items):
            raise RenameError("The preview contains blocked items. Resolve all conflicts before copying.")
        fresh = self.preview([(item.source, item.target) for item in items])
        invalid = [item for item in fresh if item.status not in {"READY", "UNCHANGED"}]
        if invalid:
            raise RenameError("The preview is no longer valid: " + "; ".join(f"{item.source.name}: {item.message}" for item in invalid))
        actionable = [item for item in fresh if item.status == "READY"]
        if not actionable:
            raise RenameError("There are no file copies to create.")

        staged: list[tuple[Path, Path]] = []
        created: list[Path] = []
        try:
            for item in actionable:
                temporary = item.target.with_name(f".cf_copy_{uuid.uuid4().hex}{item.target.suffix}")
                staged.append((temporary, item.target))
                shutil.copy2(item.source, temporary)
            for temporary, target in staged:
                if target.exists():
                    raise RenameError(f"Target appeared during copy and was not overwritten: {target}")
                temporary.rename(target)
                created.append(target)
        except Exception as exc:
            for temporary, _ in staged:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            for target in created:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            if isinstance(exc, RenameError):
                raise
            raise RenameError(f"Could not create renamed copies: {exc}") from exc

        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entries = []
        for item in actionable:
            stat = item.target.stat()
            entries.append({
                "source": str(item.source),
                "target": str(item.target),
                "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
                "device": getattr(stat, "st_dev", None),
                "file_id": getattr(stat, "st_ino", None),
            })
        operation = {
            "id": str(uuid.uuid4()),
            "timestamp": timestamp,
            "status": "applied",
            "operation_type": "copy",
            "entries": entries,
            "write_log": bool(write_log),
        }
        try:
            journal = read_json(self.journal_path, {"operations": []})
            if not isinstance(journal, dict) or not isinstance(journal.get("operations"), list):
                journal = {"operations": []}
            if write_log:
                journal["operations"].append(operation)
            else:
                journal["operations"] = [operation]
            write_json_atomic(self.journal_path, journal)
        except Exception as exc:
            for target in created:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            raise RenameError(f"Could not write the copy operation journal; created copies were removed: {exc}") from exc
        return operation

    def _transaction(self, pairs: list[tuple[Path, Path]]) -> list[tuple[Path, Path]]:
        """Two-phase rename with same-directory staging and best-effort rollback."""
        staged: list[tuple[Path, Path, Path]] = []  # original, temporary, final
        finalized: list[tuple[Path, Path, Path]] = []
        try:
            for source, target in pairs:
                if not source.exists():
                    raise RenameError(f"Source disappeared during operation: {source}")
                temporary = source.with_name(f".cf_tmp_{uuid.uuid4().hex}{source.suffix}")
                source.rename(temporary)
                staged.append((source, temporary, target))
            for original, temporary, target in staged:
                if target.exists():
                    # A target can only remain if the filesystem's case-sensitivity
                    # differs from preview assumptions or an external process raced us.
                    raise RenameError(f"Target appeared during operation: {target}")
                temporary.rename(target)
                finalized.append((original, temporary, target))
            return [(original, target) for original, _, target in staged]
        except Exception as exc:
            rollback_errors: list[str] = []
            # Return completed finals to their unique temporary names first.
            for original, temporary, target in reversed(finalized):
                try:
                    if target.exists() and not temporary.exists():
                        target.rename(temporary)
                except OSError as rollback_exc:
                    rollback_errors.append(str(rollback_exc))
            # Restore all staged sources to their original names.
            for original, temporary, _ in reversed(staged):
                try:
                    if temporary.exists() and not original.exists():
                        temporary.rename(original)
                except OSError as rollback_exc:
                    rollback_errors.append(str(rollback_exc))
            message = str(exc)
            if rollback_errors:
                message += " | Rollback requires manual attention: " + "; ".join(rollback_errors)
            raise RenameError(message) from exc

    def undo_last(self) -> dict:
        try:
            journal = read_json(self.journal_path, {"operations": []})
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise RenameError(f"The rename journal cannot be read: {exc}") from exc
        operations = journal.get("operations", []) if isinstance(journal, dict) else []
        operation = next((op for op in reversed(operations) if op.get("status") == "applied"), None)
        if not operation:
            raise RenameError("There is no applied rename operation to undo.")
        if operation.get("operation_type") == "copy":
            targets = [Path(entry["target"]) for entry in operation.get("entries", [])]
            temporary_pairs: list[tuple[Path, Path]] = []
            for entry, target in zip(operation.get("entries", []), targets):
                if not target.is_file():
                    raise RenameError(f"Cannot undo copy: created file is missing: {target}")
                stat = target.stat()
                identity_changed = (entry.get("file_id") is not None and getattr(stat, "st_ino", None) != entry.get("file_id")) or (entry.get("device") is not None and getattr(stat, "st_dev", None) != entry.get("device"))
                if stat.st_size != entry.get("size") or stat.st_mtime_ns != entry.get("mtime_ns") or identity_changed:
                    raise RenameError(f"Cannot undo safely: copied file changed or was replaced: {target}")
                temporary = target.with_name(f".cf_undo_copy_{uuid.uuid4().hex}{target.suffix}")
                temporary_pairs.append((target, temporary))

            moved: list[tuple[Path, Path]] = []
            try:
                for target, temporary in temporary_pairs:
                    target.rename(temporary)
                    moved.append((target, temporary))
                operation["status"] = "undone"
                operation["undone_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                write_json_atomic(self.journal_path, journal)
            except Exception as exc:
                operation["status"] = "applied"
                operation.pop("undone_at", None)
                rollback_errors = []
                for target, temporary in reversed(moved):
                    try:
                        if temporary.exists() and not target.exists():
                            temporary.rename(target)
                    except OSError as rollback_exc:
                        rollback_errors.append(str(rollback_exc))
                detail = f"Could not complete copy undo: {exc}"
                if rollback_errors:
                    detail += " | Rollback requires manual attention: " + "; ".join(rollback_errors)
                raise RenameError(detail) from exc
            cleanup_errors = []
            for _, temporary in moved:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError as cleanup_exc:
                    cleanup_errors.append(f"{temporary}: {cleanup_exc}")
            if cleanup_errors:
                raise RenameError("Copy undo was recorded, but temporary cleanup failed: " + "; ".join(cleanup_errors))
            return operation

        reverse_pairs: list[tuple[Path, Path]] = []
        current_ids = {_identity(Path(entry["target"])) for entry in operation.get("entries", [])}
        for entry in operation.get("entries", []):
            current = Path(entry["target"])
            original = Path(entry["source"])
            if not current.exists():
                raise RenameError(f"Cannot undo: renamed file is missing: {current}")
            if original.exists() and _identity(original) not in current_ids:
                raise RenameError(f"Cannot undo: original path is occupied by a file outside this operation: {original}")
            stat = current.stat()
            identity_changed = (entry.get("file_id") is not None and getattr(stat, "st_ino", None) != entry.get("file_id")) or (entry.get("device") is not None and getattr(stat, "st_dev", None) != entry.get("device"))
            if stat.st_size != entry.get("size") or stat.st_mtime_ns != entry.get("mtime_ns") or identity_changed:
                raise RenameError(f"Cannot undo safely: file changed or was replaced since rename: {current}")
            reverse_pairs.append((current, original))
        # Ensure reverse targets are not occupied and are unique.
        check = self.preview(reverse_pairs)
        blocked = [item for item in check if item.status not in {"READY", "UNCHANGED"}]
        if blocked:
            raise RenameError("Undo preview contains conflicts: " + "; ".join(item.message for item in blocked))
        self._transaction(reverse_pairs)
        operation["status"] = "undone"
        operation["undone_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            write_json_atomic(self.journal_path, journal)
        except Exception as exc:
            # Restore the applied state if we cannot persist the undo marker.
            try:
                self._transaction([(Path(row["source"]), Path(row["target"])) for row in operation.get("entries", [])])
                operation["status"] = "applied"
                operation.pop("undone_at", None)
            except Exception as rollback_exc:
                raise RenameError(f"Undo was performed but its journal update failed ({exc}); restoring the renamed state also failed ({rollback_exc}).") from exc
            raise RenameError(f"Could not update the journal; the rename was restored to its applied state: {exc}") from exc
        return operation

    def history(self) -> list[dict]:
        try:
            journal = read_json(self.journal_path, {"operations": []})
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise RenameError(f"The rename journal cannot be read: {exc}") from exc
        operations = journal.get("operations", []) if isinstance(journal, dict) else []
        return list(reversed(operations))
