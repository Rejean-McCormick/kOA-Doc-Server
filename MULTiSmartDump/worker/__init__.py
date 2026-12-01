"""Worker public API for the simplified multi-path ZIP dumper."""

from .snapshot_worker import MultiPathSnapshotWorker, SnapshotResult

__all__ = ["MultiPathSnapshotWorker", "SnapshotResult"]
