# diskscope

A read-only storage analyzer for Windows and Linux. It scans a directory tree,
reports the largest files, directories and file types, finds duplicate files by
content, and lists temporary-file cleanup candidates. Nothing is ever deleted
unless you explicitly ask — and even then items go to the Recycle Bin / Trash,
never a permanent delete.

## What it does

- **Usage scan** — walks a tree with `os.scandir` (never following symlinks),
  aggregates sizes bottom-up, and records permission errors instead of crashing.
- **Largest files / directories / extensions** — ranked tables for a quick view
  of where the space went.
- **Duplicate detection** — groups files with identical content using a staged
  size → partial-hash → full-hash BLAKE2b comparison, so only real candidates
  are hashed in full.
- **Cleanup candidates** — measures known temporary locations (user/system temp,
  optionally browser caches) and can move them to the Recycle Bin with
  `send2trash` after an explicit confirmation.

## Install

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

## Usage

```powershell
diskscope scan C:\Users\me\Downloads --top 20
diskscope scan C:\Users\me\Downloads --json report.json
diskscope dupes C:\Users\me\Pictures --min-size 1MB --csv dupes.csv
diskscope cleanup                 # dry run
diskscope cleanup --apply         # asks before moving anything to the Recycle Bin
```

### Commands

| Command | Description |
|---------|-------------|
| `scan <path>` | Largest files, directories and extensions; optional `--json`. |
| `dupes <path>` | Duplicate groups above `--min-size`; optional `--csv`. |
| `cleanup` | List temp-file candidates; `--apply` moves them to the Recycle Bin. |

## Optional desktop interface

A small PySide6 window is available as an optional extra:

```powershell
pip install -e ".[gui]"
diskscope-gui
```

It runs the same scanner on a background thread and shows the largest files,
directories, extensions and duplicate groups in tabs.

## Development

```powershell
pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

## License

MIT — see [LICENSE](LICENSE).
