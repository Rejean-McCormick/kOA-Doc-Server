from __future__ import annotations

import os
import re
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Optional
from zipfile import ZIP_DEFLATED, ZipFile

from ..constants import ALWAYS_IGNORE_DIRS, ALWAYS_IGNORE_EXT, ALWAYS_IGNORE_FILES
from ..gitignore_engine import GitIgnoreEngine
from .smartignore import SmartIgnore

ZIP_COMPRESSION_LEVEL = 1
EMBEDDED_INDEX_FILENAME = "SMARTDUMP_INDEX.txt"


@dataclass(frozen=True)
class SnapshotResult:
    root: Path
    zip_path: Optional[Path]
    index_path: Path
    file_count: int
    total_bytes: int


class MultiPathSnapshotWorker:
    """Create one index file, and optionally one ZIP snapshot, per selected root.

    The active exclusions intentionally mirror Smart Dumper's snapshot defaults:
    hard-coded ignored directories/extensions/files, .gitignore rules, and
    .smartignore rules.  ZIP files use DEFLATE compression level 1.
    """

    def __init__(
        self,
        roots: Iterable[Path],
        output_dir: Path,
        log_callback: Callable[[str], None],
        stop_event: Any,
        index_only: bool = False,
    ) -> None:
        self.roots = [Path(p).expanduser().resolve() for p in roots]
        self.output_root = Path(output_dir).expanduser().resolve()
        self.output_dir: Path = self.output_root
        self.log = log_callback
        self.stop_event = stop_event
        self.index_only = bool(index_only)
        self.results: list[SnapshotResult] = []
        self.errors: list[str] = []
        self.last_exception_traceback: Optional[str] = None

    def check_stop(self) -> None:
        if getattr(self.stop_event, "is_set", lambda: False)():
            raise InterruptedError("Stopped by user.")

    @staticmethod
    def _safe_name(value: str) -> str:
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip(" .")
        return cleaned or "Folder"

    def _make_run_folder(self) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = self.output_root / f"SmartDump_{timestamp}"
        candidate = base
        suffix = 2
        while candidate.exists():
            candidate = self.output_root / f"{base.name}_{suffix}"
            suffix += 1
        candidate.mkdir(parents=True, exist_ok=False)
        return candidate.resolve()

    def _is_output_path(self, candidate: Path) -> bool:
        """Exclude the selected output root and this run folder if inside a source."""
        try:
            resolved = candidate.resolve()
        except Exception:
            return False

        output_path = self.output_dir
        try:
            return resolved == output_path or output_path in resolved.parents
        except Exception:
            return False

    def _build_filters(self, root: Path) -> tuple[SmartIgnore, GitIgnoreEngine]:
        smartignore = SmartIgnore(
            root_dir=root,
            log=self.log,
            use_smartignore_exclude=True,
            create_smartignore_paths_index=False,
        )
        smartignore.load()

        gitignore = GitIgnoreEngine(
            root_dir=root,
            always_ignore_dirs=ALWAYS_IGNORE_DIRS,
            log=self.log,
            check_stop=self.check_stop,
            is_custom_excluded=self._is_output_path,
            exclusion_mode_getter=lambda: "Fully Exclude",
        )
        gitignore.load_all_gitignores()
        return smartignore, gitignore

    def _collect_files(self, root: Path) -> list[Path]:
        smartignore, gitignore = self._build_filters(root)
        found: list[Path] = []

        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            self.check_stop()
            current_dir = Path(dirpath).resolve()

            kept_dirs: list[str] = []
            for dirname in dirnames:
                self.check_stop()
                if dirname in ALWAYS_IGNORE_DIRS:
                    continue

                full_dir = (current_dir / dirname).resolve()
                if self._is_output_path(full_dir):
                    continue

                try:
                    rel_dir = full_dir.relative_to(root).as_posix()
                except Exception:
                    continue

                # Same effective exclusions as the existing Smart Dumper:
                # root .smartignore support plus all discovered .gitignore/
                # .smartignore rules through GitIgnoreEngine.
                if smartignore.patterns and smartignore.match(rel_dir, is_dir=True):
                    continue
                if gitignore.match_ignore(full_dir, is_dir=True):
                    continue

                kept_dirs.append(dirname)

            dirnames[:] = kept_dirs

            for filename in filenames:
                self.check_stop()
                full_file = (current_dir / filename).resolve()

                try:
                    rel_file = full_file.relative_to(root).as_posix()
                except Exception:
                    # Symlinks resolving outside the selected root are never archived.
                    continue

                if not full_file.is_file():
                    continue
                if self._is_output_path(full_file):
                    continue
                if filename in ALWAYS_IGNORE_FILES:
                    continue
                if full_file.suffix.lower() in ALWAYS_IGNORE_EXT:
                    continue
                if smartignore.patterns and smartignore.match(rel_file, is_dir=False):
                    continue
                if gitignore.match_ignore(full_file, is_dir=False):
                    continue

                found.append(full_file)

        found.sort(key=lambda p: p.relative_to(root).as_posix().lower())
        return found

    @staticmethod
    def _build_index_text(
        root: Path,
        zip_name: Optional[str],
        files: list[Path],
        *,
        index_only: bool = False,
    ) -> tuple[str, int]:
        total_bytes = 0
        lines = [
            "SMART DUMPER INDEX",
            "==================",
            f"generated_at: {datetime.now().isoformat()}",
            f"source_root: {root}",
            f"mode: {'index_only' if index_only else 'snapshot'}",
            f"zip_file: {zip_name if zip_name else 'not generated'}",
            f"embedded_index: {'not generated' if index_only else EMBEDDED_INDEX_FILENAME}",
            f"file_count: {len(files)}",
            f"compression: {'n/a' if index_only else 'ZIP_DEFLATED level 1'}",
            "",
            "FILES",
            "-----",
        ]

        for path in files:
            try:
                size = int(path.stat().st_size)
            except Exception:
                size = 0
            total_bytes += size
            rel = path.relative_to(root).as_posix()
            lines.append(f"{rel}\t{size} bytes")

        lines.insert(8, f"total_bytes: {total_bytes}")
        return "\n".join(lines).rstrip() + "\n", total_bytes

    def file_progress(self, done: int, total: int) -> None:
        """Optional per-snapshot file counter for embedded clients."""

    def _write_snapshot(self, root: Path, repo_stem: str) -> SnapshotResult:
        self.log(f"\n[{root.name}] Scanning: {root}")
        files = []
        seen = {EMBEDDED_INDEX_FILENAME.casefold()}
        for source in self._collect_files(root):
            self.check_stop()
            relative = source.relative_to(root).as_posix()
            identity = relative.casefold()
            if identity == EMBEDDED_INDEX_FILENAME.casefold():
                self.log(f"Reserved embedded index omitted from source list: {relative}")
                continue
            if identity in seen:
                raise ValueError(f"Duplicate snapshot path: {relative}")
            seen.add(identity)
            files.append(source)
        self.check_stop()

        zip_name = f"{repo_stem}_Code_snapshot.zip"
        index_name = f"{repo_stem}_Index_Code_snapshot.txt"
        zip_path = self.output_dir / zip_name
        index_path = self.output_dir / index_name
        temp_zip = self.output_dir / f".{zip_name}.partial"

        index_text, total_bytes = self._build_index_text(root, zip_name, files)
        index_path.write_text(index_text, encoding="utf-8")

        try:
            with ZipFile(
                temp_zip,
                "w",
                compression=ZIP_DEFLATED,
                compresslevel=ZIP_COMPRESSION_LEVEL,
                strict_timestamps=False,
            ) as archive:
                for n, source_path in enumerate(files, 1):
                    self.check_stop()
                    arcname = source_path.relative_to(root).as_posix()
                    archive.write(source_path, arcname=arcname)
                    if n % 100 == 0 or n == len(files): self.file_progress(n, len(files))
                archive.writestr(EMBEDDED_INDEX_FILENAME, index_text)

            temp_zip.replace(zip_path)
        except Exception:
            try:
                temp_zip.unlink(missing_ok=True)
            except Exception:
                pass
            try:
                index_path.unlink(missing_ok=True)
            except Exception:
                pass
            raise

        self.log(
            f"[{root.name}] Created {zip_name} + {index_name} "
            f"({len(files)} file(s), {total_bytes} bytes)."
        )
        return SnapshotResult(
            root=root,
            zip_path=zip_path,
            index_path=index_path,
            file_count=len(files),
            total_bytes=total_bytes,
        )

    def _write_index_only(self, root: Path, repo_stem: str) -> SnapshotResult:
        self.log(f"\n[{root.name}] Scanning: {root}")
        files = self._collect_files(root)
        self.check_stop()

        index_name = f"{repo_stem}_Index_Code_snapshot.txt"
        index_path = self.output_dir / index_name
        index_text, total_bytes = self._build_index_text(
            root,
            None,
            files,
            index_only=True,
        )
        index_path.write_text(index_text, encoding="utf-8")

        self.log(
            f"[{root.name}] Created {index_name} only "
            f"({len(files)} file(s), {total_bytes} bytes)."
        )
        return SnapshotResult(
            root=root,
            zip_path=None,
            index_path=index_path,
            file_count=len(files),
            total_bytes=total_bytes,
        )

    def run(self) -> None:
        try:
            self.output_root.mkdir(parents=True, exist_ok=True)
            self.output_dir = self._make_run_folder()
            self.log(f"Output: {self.output_dir}")

            used_stems: set[str] = set()
            for root in self.roots:
                self.check_stop()
                if not root.is_dir():
                    message = f"Invalid folder skipped: {root}"
                    self.errors.append(message)
                    self.log(f"(error) {message}")
                    continue

                repo_name = self._safe_name(root.name)
                stem = repo_name
                number = 2
                while stem.lower() in used_stems:
                    stem = f"{repo_name}_{number}"
                    number += 1
                used_stems.add(stem.lower())

                try:
                    if self.index_only:
                        self.results.append(self._write_index_only(root, stem))
                    else:
                        self.results.append(self._write_snapshot(root, stem))
                except InterruptedError:
                    raise
                except Exception as exc:
                    message = f"{root}: {exc}"
                    self.errors.append(message)
                    operation = "Index" if self.index_only else "Snapshot"
                    self.log(f"(error) {operation} failed for {message}")

            if self.errors:
                self.log(f"\nCompleted with {len(self.errors)} error(s).")
            else:
                artifact = "index(es)" if self.index_only else "snapshot(s)"
                self.log(f"\nSUCCESS: {len(self.results)} {artifact} created.")

        except InterruptedError:
            self.log("\n!!! PROCESS STOPPED BY USER !!!")
        except Exception:
            self.last_exception_traceback = traceback.format_exc()
            self.log("ERROR: Unhandled exception in MultiPathSnapshotWorker.")
            self.log(self.last_exception_traceback)
