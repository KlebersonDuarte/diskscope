import csv
import json

from diskscope.duplicates import find_duplicates_in_tree
from diskscope.export import duplicate_rows, scan_report, write_csv, write_json
from diskscope.scanner import scan


def test_scan_report_and_json(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"x" * 100)
    root = scan(tmp_path)
    report = scan_report(root, top=5)
    assert report["total_size"] == 100
    assert report["file_count"] == 1

    out = tmp_path / "report.json"
    write_json(report, out)
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["file_count"] == 1


def test_duplicate_rows_and_csv(tmp_path):
    content = b"abc" * 500
    (tmp_path / "x.dat").write_bytes(content)
    (tmp_path / "y.dat").write_bytes(content)
    root = scan(tmp_path)
    groups = find_duplicates_in_tree(root, min_size=1)

    rows = duplicate_rows(groups)
    assert len(rows) == 2
    assert all(row["group"] == 1 for row in rows)

    out = tmp_path / "dupes.csv"
    write_csv(rows, out, header=["group", "size", "wasted_bytes", "path"])
    with open(out, newline="", encoding="utf-8") as fh:
        read_back = list(csv.DictReader(fh))
    assert len(read_back) == 2
