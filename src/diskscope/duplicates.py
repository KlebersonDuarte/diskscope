"""Duplicate-file detection by size then BLAKE2b content hashing."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from .scanner import DirectoryNode, FileEntry

PARTIAL_READ_SIZE = 64 * 1024
_STREAM_CHUNK = 1024 * 1024


@dataclass(slots=True)
class DuplicateGroup:
    """A set of files sharing identical content."""

    size: int
    paths: list[str]

    @property
    def count(self) -> int:
        return len(self.paths)

    @property
    def wasted_bytes(self) -> int:
        """Reclaimable space if all but one copy were removed."""
        return self.size * (self.count - 1)


def _hash_file(path: str, *, limit: int | None = None) -> str | None:
    """BLAKE2b digest of ``path``; ``limit`` caps the bytes read.

    Returns ``None`` when the file cannot be read.
    """
    digest = hashlib.blake2b()
    remaining = limit
    try:
        with open(path, "rb") as fh:
            while True:
                to_read = _STREAM_CHUNK
                if remaining is not None:
                    if remaining <= 0:
                        break
                    to_read = min(to_read, remaining)
                chunk = fh.read(to_read)
                if not chunk:
                    break
                digest.update(chunk)
                if remaining is not None:
                    remaining -= len(chunk)
    except (PermissionError, OSError):
        return None
    return digest.hexdigest()


def find_duplicates(
    files: Iterable[FileEntry],
    *,
    min_size: int = 1,
) -> list[DuplicateGroup]:
    """Group ``files`` that share identical content.

    The scan is staged for efficiency: candidates are first grouped by size,
    then by a partial hash of the first 64 KiB, and only the survivors get a
    full hash. Empty files (and anything below ``min_size``) are skipped.
    """
    by_size: dict[int, list[str]] = defaultdict(list)
    for entry in files:
        if entry.size >= min_size and entry.size > 0:
            by_size[entry.size].append(entry.path)

    groups: list[DuplicateGroup] = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        for candidate_paths in _refine(paths, limit=PARTIAL_READ_SIZE):
            if len(candidate_paths) < 2:
                continue
            for confirmed in _refine(candidate_paths, limit=None):
                if len(confirmed) >= 2:
                    groups.append(DuplicateGroup(size=size, paths=sorted(confirmed)))

    groups.sort(key=lambda g: g.wasted_bytes, reverse=True)
    return groups


def _refine(paths: list[str], *, limit: int | None) -> list[list[str]]:
    """Split ``paths`` into buckets sharing the same (possibly partial) hash."""
    buckets: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        digest = _hash_file(path, limit=limit)
        if digest is not None:
            buckets[digest].append(path)
    return list(buckets.values())


def find_duplicates_in_tree(
    root: DirectoryNode,
    *,
    min_size: int = 1,
) -> list[DuplicateGroup]:
    """Convenience wrapper that scans every file beneath ``root``."""
    return find_duplicates(root.iter_files(), min_size=min_size)


def total_wasted(groups: Iterable[DuplicateGroup]) -> int:
    return sum(g.wasted_bytes for g in groups)
