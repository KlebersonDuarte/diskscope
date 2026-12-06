from diskscope.scanner import scan
from diskscope.stats import largest_dirs, largest_files, size_by_extension


def _build_tree(root):
    (root / "big.txt").write_bytes(b"x" * 300)
    (root / "small.txt").write_bytes(b"y" * 10)
    sub = root / "sub"
    sub.mkdir()
    (sub / "mid.log").write_bytes(b"z" * 100)
    return root


def test_largest_files(tmp_path):
    _build_tree(tmp_path)
    root = scan(tmp_path)
    files = largest_files(root, 2)
    assert [f.size for f in files] == [300, 100]


def test_largest_dirs_excludes_root(tmp_path):
    _build_tree(tmp_path)
    root = scan(tmp_path)
    dirs = largest_dirs(root, 5)
    assert dirs
    assert all(d.path != root.path for d in dirs)
    assert dirs[0].path.endswith("sub")


def test_size_by_extension(tmp_path):
    _build_tree(tmp_path)
    root = scan(tmp_path)
    sizes = {s.extension: s.total_size for s in size_by_extension(root)}
    assert sizes[".txt"] == 310
    assert sizes[".log"] == 100
