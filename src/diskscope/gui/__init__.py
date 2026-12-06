"""PySide6 desktop interface for DiskScope."""

from __future__ import annotations


def main() -> int:
    """Entry point for the ``diskscope-gui`` script."""
    from .app import run

    return run()


__all__ = ["main"]
