"""DiskScope: a read-only storage analyzer for Windows and Linux."""

from __future__ import annotations

from .cleanup import CleanupLocation, CleanupReport, scan_cleanup_candidates, send_to_trash
from .duplicates import DuplicateGroup, find_duplicates, find_duplicates_in_tree
from .formatting import human_size, parse_size
from .scanner import DirectoryNode, FileEntry, ScanCancelled, ScanProgress, scan
from .stats import ExtensionStat, largest_dirs, largest_files, size_by_extension

__version__ = "0.1.0"

__all__ = [
    "CleanupLocation",
    "CleanupReport",
    "DirectoryNode",
    "DuplicateGroup",
    "ExtensionStat",
    "FileEntry",
    "ScanCancelled",
    "ScanProgress",
    "__version__",
    "find_duplicates",
    "find_duplicates_in_tree",
    "human_size",
    "largest_dirs",
    "largest_files",
    "parse_size",
    "scan",
    "scan_cleanup_candidates",
    "send_to_trash",
    "size_by_extension",
]
