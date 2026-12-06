"""Filesystem scanner building a directory tree with aggregated sizes."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event

ProgressCallback = Callable[["ScanProgress"], None]


@dataclass(slots=True)
class ScanProgress:
    """Snapshot of scan progress passed to the optional progress callback."""

    current_path: str
    files_seen: int
    dirs_seen: int
    bytes_seen: int


@dataclass(slots=True)
class FileEntry:
    """A single regular file discovered during the scan."""

    path: str
    size: int

    @property
    def name(self) -> str:
        return os.path.basename(self.path)


@dataclass(slots=True)
class DirectoryNode:
    """A directory with its files, subdirectories and aggregated totals."""

    path: str
    children: list[DirectoryNode] = field(default_factory=list)
    files: list[FileEntry] = field(default_factory=list)
    total_size: int = 0
    file_count: int = 0
    dir_count: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return os.path.basename(self.path.rstrip(os.sep)) or self.path

    def iter_dirs(self) -> list[DirectoryNode]:
        """Depth-first list of this node and all descendant directories."""
        stack = [self]
        out: list[DirectoryNode] = []
        while stack:
            node = stack.pop()
            out.append(node)
            stack.extend(node.children)
        return out

    def iter_files(self):
        """Yield every :class:`FileEntry` beneath this node."""
        for node in self.iter_dirs():
            yield from node.files


class ScanCancelled(RuntimeError):
    """Raised when a scan is cancelled through its :class:`threading.Event`."""


def scan(
    root: str | os.PathLike[str],
    *,
    progress: ProgressCallback | None = None,
    cancel: Event | None = None,
    progress_interval: int = 200,
) -> DirectoryNode:
    """Scan ``root`` iteratively and return an aggregated directory tree.

    The walk uses :func:`os.scandir`, never follows symlinks, and records
    (rather than raises) permission problems on the owning node. Aggregated
    sizes and counts are propagated up to every ancestor.
    """
    root_path = Path(root)
    if not root_path.exists():
        raise FileNotFoundError(f"path does not exist: {root_path}")
    if not root_path.is_dir():
        raise NotADirectoryError(f"not a directory: {root_path}")

    root_node = DirectoryNode(path=str(root_path))
    nodes: dict[str, DirectoryNode] = {root_node.path: root_node}
    stack: list[str] = [root_node.path]

    files_seen = 0
    dirs_seen = 0
    bytes_seen = 0

    while stack:
        if cancel is not None and cancel.is_set():
            raise ScanCancelled("scan cancelled")

        current = stack.pop()
        node = nodes[current]
        dirs_seen += 1

        try:
            scandir_it = os.scandir(current)
        except (PermissionError, OSError) as exc:
            node.errors.append(f"{type(exc).__name__}: {exc}")
            continue

        with scandir_it:
            while True:
                try:
                    entry = next(scandir_it)
                except StopIteration:
                    break
                except (PermissionError, OSError) as exc:
                    node.errors.append(f"{type(exc).__name__}: {exc}")
                    break

                try:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        child = DirectoryNode(path=entry.path)
                        nodes[entry.path] = child
                        node.children.append(child)
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        size = entry.stat(follow_symlinks=False).st_size
                        node.files.append(FileEntry(path=entry.path, size=size))
                        files_seen += 1
                        bytes_seen += size
                except (PermissionError, OSError) as exc:
                    node.errors.append(f"{type(exc).__name__}: {exc}")

        if progress is not None and files_seen % progress_interval == 0:
            progress(
                ScanProgress(
                    current_path=current,
                    files_seen=files_seen,
                    dirs_seen=dirs_seen,
                    bytes_seen=bytes_seen,
                )
            )

    _aggregate(root_node)

    if progress is not None:
        progress(
            ScanProgress(
                current_path=root_node.path,
                files_seen=files_seen,
                dirs_seen=dirs_seen,
                bytes_seen=bytes_seen,
            )
        )

    return root_node


def _aggregate(root: DirectoryNode) -> None:
    """Fill ``total_size``, ``file_count`` and ``dir_count`` bottom-up."""
    order = root.iter_dirs()
    for node in reversed(order):
        size = sum(f.size for f in node.files)
        files = len(node.files)
        dirs = 0
        for child in node.children:
            size += child.total_size
            files += child.file_count
            dirs += child.dir_count + 1
        node.total_size = size
        node.file_count = files
        node.dir_count = dirs
