"""Export scan results and duplicate reports to JSON and CSV."""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from .duplicates import DuplicateGroup
from .scanner import DirectoryNode
from .stats import largest_dirs, largest_files, size_by_extension


def scan_report(root: DirectoryNode, *, top: int = 20) -> dict[str, Any]:
    """Build a JSON-serializable summary of a scanned tree."""
    return {
        "root": root.path,
        "total_size": root.total_size,
        "file_count": root.file_count,
        "dir_count": root.dir_count,
        "largest_files": [{"path": f.path, "size": f.size} for f in largest_files(root, top)],
        "largest_dirs": [
            {"path": d.path, "total_size": d.total_size, "file_count": d.file_count}
            for d in largest_dirs(root, top)
        ],
        "by_extension": [
            {"extension": s.extension, "total_size": s.total_size, "file_count": s.file_count}
            for s in size_by_extension(root, top)
        ],
    }


def duplicate_rows(groups: Iterable[DuplicateGroup]) -> list[dict[str, Any]]:
    """Flatten duplicate groups into one row per file, keyed by group index."""
    rows: list[dict[str, Any]] = []
    for group_id, group in enumerate(groups, start=1):
        for path in group.paths:
            rows.append(
                {
                    "group": group_id,
                    "size": group.size,
                    "wasted_bytes": group.wasted_bytes,
                    "path": path,
                }
            )
    return rows


def write_json(data: Any, path: str | os.PathLike[str]) -> None:
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def write_csv(
    rows: Sequence[dict[str, Any]],
    path: str | os.PathLike[str],
    *,
    header: Sequence[str],
) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(header))
        writer.writeheader()
        writer.writerows(rows)
