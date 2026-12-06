"""Background scan worker running the core scanner off the UI thread."""

from __future__ import annotations

from dataclasses import dataclass
from threading import Event

from PySide6.QtCore import QThread, Signal

from ..duplicates import DuplicateGroup, find_duplicates_in_tree
from ..scanner import DirectoryNode, ScanCancelled, ScanProgress, scan


@dataclass(slots=True)
class ScanResult:
    """Everything the UI needs after a completed scan."""

    root: DirectoryNode
    duplicates: list[DuplicateGroup]


class ScanWorker(QThread):
    """Run a scan (and duplicate detection) and report progress via signals."""

    progressed = Signal(object)  # ScanProgress
    finished_ok = Signal(object)  # ScanResult
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, path: str, *, min_duplicate_size: int = 1024 * 1024) -> None:
        super().__init__()
        self._path = path
        self._min_duplicate_size = min_duplicate_size
        self._cancel = Event()

    def cancel(self) -> None:
        self._cancel.set()

    def _emit_progress(self, progress: ScanProgress) -> None:
        self.progressed.emit(progress)

    def run(self) -> None:  # noqa: D401 - QThread entry point
        try:
            root = scan(self._path, progress=self._emit_progress, cancel=self._cancel)
            duplicates = find_duplicates_in_tree(root, min_size=self._min_duplicate_size)
        except ScanCancelled:
            self.cancelled.emit()
        except (FileNotFoundError, NotADirectoryError, OSError) as exc:
            self.failed.emit(str(exc))
        else:
            self.finished_ok.emit(ScanResult(root=root, duplicates=duplicates))
