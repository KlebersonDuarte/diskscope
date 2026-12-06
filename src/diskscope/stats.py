"""Aggregated statistics derived from a scanned directory tree."""

from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass

from .scanner import DirectoryNode, FileEntry


@dataclass(slots=True)
class ExtensionStat:
    extension: str
    total_size: int
    file_count: int


def largest_files(root: DirectoryNode, top: int = 20) -> list[FileEntry]:
    """Return the ``top`` largest files beneath ``root``, biggest first."""
    return sorted(root.iter_files(), key=lambda f: f.size, reverse=True)[:top]


def largest_dirs(root: DirectoryNode, top: int = 20) -> list[DirectoryNode]:
    """Return the ``top`` largest directories, biggest first.

    The root itself is excluded so the result highlights what lives inside it.
    """
    dirs = [d for d in root.iter_dirs() if d.path != root.path]
    return sorted(dirs, key=lambda d: d.total_size, reverse=True)[:top]


def size_by_extension(root: DirectoryNode, top: int | None = None) -> list[ExtensionStat]:
    """Aggregate total size and file count per file extension."""
    totals: dict[str, int] = defaultdict(int)
    counts: dict[str, int] = defaultdict(int)
    for entry in root.iter_files():
        ext = os.path.splitext(entry.name)[1].lower() or "(no extension)"
        totals[ext] += entry.size
        counts[ext] += 1

    stats = [
        ExtensionStat(extension=ext, total_size=totals[ext], file_count=counts[ext])
        for ext in totals
    ]
    stats.sort(key=lambda s: s.total_size, reverse=True)
    if top is not None:
        stats = stats[:top]
    return stats
