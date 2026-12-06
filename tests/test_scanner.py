import pytest

from diskscope.scanner import scan


def _build_tree(root):
    (root / "a.txt").write_bytes(b"x" * 100)
    sub = root / "sub"
    sub.mkdir()
    (sub / "b.txt").write_bytes(b"y" * 200)
    (sub / "c.bin").write_bytes(b"z" * 50)
    return root


def test_scan_aggregates_sizes_and_counts(tmp_path):
    _build_tree(tmp_path)
    root = scan(tmp_path)
    assert root.total_size == 350
    assert root.file_count == 3
    assert root.dir_count == 1


def test_scan_missing_path(tmp_path):
    with pytest.raises(FileNotFoundError):
        scan(tmp_path / "does-not-exist")


def test_scan_rejects_file(tmp_path):
    target = tmp_path / "file.txt"
    target.write_text("data")
    with pytest.raises(NotADirectoryError):
        scan(target)
