"""Discovery and safe removal of temporary-file cleanup candidates."""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class CleanupLocation:
    """A known temporary location and what it currently holds."""

    label: str
    path: str
    exists: bool
    file_count: int = 0
    total_size: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass(slots=True)
class CleanupReport:
    locations: list[CleanupLocation]

    @property
    def reclaimable_bytes(self) -> int:
        return sum(loc.total_size for loc in self.locations)

    @property
    def candidate_count(self) -> int:
        return sum(loc.file_count for loc in self.locations)


def _env_path(var: str, *suffix: str) -> Path | None:
    base = os.environ.get(var)
    if not base:
        return None
    return Path(base, *suffix)


def known_temp_locations(*, include_browser_caches: bool = False) -> list[tuple[str, Path]]:
    """Return labelled candidate temp directories for the current platform."""
    candidates: list[tuple[str, Path | None]] = [
        ("User TEMP", _env_path("TEMP")),
        ("User TMP", _env_path("TMP")),
        ("LocalAppData Temp", _env_path("LOCALAPPDATA", "Temp")),
        ("Windows Temp", _env_path("SYSTEMROOT", "Temp")),
    ]

    if os.name != "nt":
        candidates.append(("System /tmp", Path("/tmp")))
        candidates.append(("System /var/tmp", Path("/var/tmp")))

    if include_browser_caches:
        candidates.extend(_browser_cache_candidates())

    seen: set[str] = set()
    result: list[tuple[str, Path]] = []
    for label, path in candidates:
        if path is None:
            continue
        key = os.path.normcase(str(path))
        if key in seen:
            continue
        seen.add(key)
        result.append((label, path))
    return result


def _browser_cache_candidates() -> list[tuple[str, Path | None]]:
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return []
    base = Path(local)
    return [
        ("Chrome cache", base / "Google" / "Chrome" / "User Data" / "Default" / "Cache"),
        ("Edge cache", base / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache"),
    ]


def _measure(path: Path) -> tuple[int, int, list[str]]:
    file_count = 0
    total_size = 0
    errors: list[str] = []
    stack = [str(path)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            total_size += entry.stat(follow_symlinks=False).st_size
                            file_count += 1
                    except (PermissionError, OSError) as exc:
                        errors.append(f"{type(exc).__name__}: {entry.path}")
        except (PermissionError, OSError) as exc:
            errors.append(f"{type(exc).__name__}: {current}")
    return file_count, total_size, errors


def scan_cleanup_candidates(*, include_browser_caches: bool = False) -> CleanupReport:
    """Measure every known temp location without deleting anything."""
    locations: list[CleanupLocation] = []
    for label, path in known_temp_locations(include_browser_caches=include_browser_caches):
        if not path.is_dir():
            locations.append(CleanupLocation(label=label, path=str(path), exists=False))
            continue
        file_count, total_size, errors = _measure(path)
        locations.append(
            CleanupLocation(
                label=label,
                path=str(path),
                exists=True,
                file_count=file_count,
                total_size=total_size,
                errors=errors,
            )
        )
    return CleanupReport(locations=locations)


def send_to_trash(paths: Iterable[str]) -> tuple[int, list[str]]:
    """Move ``paths`` to the Recycle Bin / Trash via :mod:`send2trash`.

    Returns the number of items trashed and a list of error messages. This is
    the only function in DiskScope that removes anything, and it never deletes
    permanently.
    """
    try:
        from send2trash import send2trash
    except ImportError as exc:  # pragma: no cover - dependency always present
        raise RuntimeError("send2trash is required for cleanup removal") from exc

    trashed = 0
    errors: list[str] = []
    for path in paths:
        try:
            send2trash(path)
            trashed += 1
        except Exception as exc:  # noqa: BLE001 - surface any backend failure
            errors.append(f"{path}: {exc}")
    return trashed, errors
