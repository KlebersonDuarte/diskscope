"""Typer command-line interface for DiskScope."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .cleanup import scan_cleanup_candidates, send_to_trash
from .duplicates import find_duplicates_in_tree, total_wasted
from .export import duplicate_rows, scan_report, write_csv, write_json
from .formatting import human_size, parse_size
from .scanner import scan as scan_tree
from .stats import largest_dirs, largest_files, size_by_extension

app = typer.Typer(
    add_completion=False,
    help="Read-only storage analyzer: scan usage, find duplicates, review cleanup candidates.",
    no_args_is_help=True,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"diskscope {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """DiskScope command-line interface."""


@app.command("scan")
def scan_command(
    path: Annotated[Path, typer.Argument(help="Directory to analyze.")],
    top: Annotated[int, typer.Option("--top", help="How many entries to list.")] = 20,
    json_out: Annotated[
        Path | None, typer.Option("--json", help="Write the full report to a JSON file.")
    ] = None,
) -> None:
    """Scan a directory and report its largest files, directories and extensions."""
    try:
        root = scan_tree(path)
    except (FileNotFoundError, NotADirectoryError) as exc:
        console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(
        f"[bold]{root.path}[/bold] - {human_size(root.total_size)} "
        f"across {root.file_count} files in {root.dir_count} directories"
    )

    files_table = Table(title=f"Top {top} largest files", expand=True)
    files_table.add_column("Size", justify="right", style="cyan", no_wrap=True)
    files_table.add_column("Path", overflow="fold")
    for entry in largest_files(root, top):
        files_table.add_row(human_size(entry.size), entry.path)
    console.print(files_table)

    dirs_table = Table(title=f"Top {top} largest directories", expand=True)
    dirs_table.add_column("Size", justify="right", style="cyan", no_wrap=True)
    dirs_table.add_column("Files", justify="right")
    dirs_table.add_column("Path", overflow="fold")
    for node in largest_dirs(root, top):
        dirs_table.add_row(human_size(node.total_size), str(node.file_count), node.path)
    console.print(dirs_table)

    ext_table = Table(title="Size by extension", expand=True)
    ext_table.add_column("Extension", style="magenta")
    ext_table.add_column("Size", justify="right", style="cyan")
    ext_table.add_column("Files", justify="right")
    for stat in size_by_extension(root, top):
        ext_table.add_row(stat.extension, human_size(stat.total_size), str(stat.file_count))
    console.print(ext_table)

    if json_out is not None:
        write_json(scan_report(root, top=top), json_out)
        console.print(f"[green]JSON report written to[/green] {json_out}")


@app.command("dupes")
def dupes_command(
    path: Annotated[Path, typer.Argument(help="Directory to search for duplicates.")],
    min_size: Annotated[
        str, typer.Option("--min-size", help="Ignore files smaller than this (e.g. 1MB).")
    ] = "1MB",
    csv_out: Annotated[
        Path | None, typer.Option("--csv", help="Write the duplicate report to a CSV file.")
    ] = None,
) -> None:
    """Find duplicate files grouped by identical content."""
    try:
        threshold = parse_size(min_size)
    except ValueError as exc:
        console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    try:
        root = scan_tree(path)
    except (FileNotFoundError, NotADirectoryError) as exc:
        console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    groups = find_duplicates_in_tree(root, min_size=threshold)
    if not groups:
        console.print("[green]No duplicates found.[/green]")
        return

    table = Table(title="Duplicate groups", expand=True)
    table.add_column("Copies", justify="right")
    table.add_column("Each", justify="right", style="cyan")
    table.add_column("Reclaimable", justify="right", style="yellow")
    table.add_column("Example", overflow="fold")
    for group in groups:
        table.add_row(
            str(group.count),
            human_size(group.size),
            human_size(group.wasted_bytes),
            group.paths[0],
        )
    console.print(table)
    console.print(
        f"[bold]{len(groups)}[/bold] duplicate groups, "
        f"[yellow]{human_size(total_wasted(groups))}[/yellow] reclaimable"
    )

    if csv_out is not None:
        write_csv(
            duplicate_rows(groups),
            csv_out,
            header=["group", "size", "wasted_bytes", "path"],
        )
        console.print(f"[green]CSV report written to[/green] {csv_out}")


@app.command("cleanup")
def cleanup_command(
    apply: Annotated[
        bool, typer.Option("--apply", help="Send candidates to the Recycle Bin (asks first).")
    ] = False,
    browser_caches: Annotated[
        bool, typer.Option("--browser-caches", help="Also include known browser cache folders.")
    ] = False,
) -> None:
    """List temporary-file cleanup candidates (dry run unless --apply is given)."""
    report = scan_cleanup_candidates(include_browser_caches=browser_caches)

    table = Table(title="Cleanup candidates", expand=True)
    table.add_column("Location", style="magenta")
    table.add_column("Size", justify="right", style="cyan")
    table.add_column("Files", justify="right")
    table.add_column("Path", overflow="fold")
    for loc in report.locations:
        if not loc.exists:
            table.add_row(loc.label, "-", "-", f"[dim]{loc.path} (missing)[/dim]")
            continue
        table.add_row(loc.label, human_size(loc.total_size), str(loc.file_count), loc.path)
    console.print(table)
    console.print(
        f"[bold]{report.candidate_count}[/bold] candidate files, "
        f"[yellow]{human_size(report.reclaimable_bytes)}[/yellow] reclaimable"
    )

    if not apply:
        console.print("[dim]Dry run. Re-run with --apply to move these to the Recycle Bin.[/dim]")
        return

    if report.candidate_count == 0:
        console.print("[green]Nothing to remove.[/green]")
        return

    confirmed = typer.confirm(
        f"Move {report.candidate_count} files "
        f"({human_size(report.reclaimable_bytes)}) to the Recycle Bin?"
    )
    if not confirmed:
        console.print("[yellow]Aborted.[/yellow]")
        raise typer.Exit(code=1)

    targets = [loc.path for loc in report.locations if loc.exists and loc.file_count]
    trashed, errors = send_to_trash(targets)
    console.print(f"[green]Moved {trashed} locations to the Recycle Bin.[/green]")
    for message in errors:
        console.print(f"[red]{message}[/red]")


if __name__ == "__main__":  # pragma: no cover
    app()
