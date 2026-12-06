"""Human-readable formatting helpers for sizes and counts."""

from __future__ import annotations

_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")
_SIZE_SUFFIXES = {
    "B": 1,
    "K": 1024,
    "KB": 1024,
    "KIB": 1024,
    "M": 1024**2,
    "MB": 1024**2,
    "MIB": 1024**2,
    "G": 1024**3,
    "GB": 1024**3,
    "GIB": 1024**3,
    "T": 1024**4,
    "TB": 1024**4,
    "TIB": 1024**4,
}


def human_size(num_bytes: int | float, precision: int = 1) -> str:
    """Return a binary (IEC) human-readable size such as ``1.5 MiB``."""
    value = float(num_bytes)
    sign = "-" if value < 0 else ""
    value = abs(value)
    for unit in _UNITS:
        if value < 1024 or unit == _UNITS[-1]:
            if unit == "B":
                return f"{sign}{int(value)} {unit}"
            return f"{sign}{value:.{precision}f} {unit}"
        value /= 1024
    return f"{sign}{value:.{precision}f} {_UNITS[-1]}"


def parse_size(text: str) -> int:
    """Parse a size string like ``1MB``, ``512KiB`` or ``1024`` into bytes.

    Decimal (KB) and binary (KiB) suffixes are both treated as powers of 1024,
    which is the convention used throughout DiskScope.
    """
    cleaned = text.strip().upper().replace(" ", "")
    if not cleaned:
        raise ValueError("empty size string")

    digits = cleaned
    suffix = ""
    while digits and (digits[-1].isalpha()):
        suffix = digits[-1] + suffix
        digits = digits[:-1]

    if not digits:
        raise ValueError(f"no numeric part in size {text!r}")

    multiplier = _SIZE_SUFFIXES.get(suffix or "B")
    if multiplier is None:
        raise ValueError(f"unknown size suffix {suffix!r} in {text!r}")

    return int(float(digits) * multiplier)
