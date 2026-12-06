from diskscope.duplicates import find_duplicates_in_tree, total_wasted
from diskscope.scanner import scan


def test_finds_content_duplicates(tmp_path):
    content = b"duplicate-content" * 1000
    (tmp_path / "one.dat").write_bytes(content)
    (tmp_path / "two.dat").write_bytes(content)
    (tmp_path / "unique.dat").write_bytes(b"something else")
    root = scan(tmp_path)

    groups = find_duplicates_in_tree(root, min_size=1)
    assert len(groups) == 1
    group = groups[0]
    assert group.count == 2
    assert group.size == len(content)
    assert group.wasted_bytes == len(content)
    assert total_wasted(groups) == len(content)


def test_min_size_filters_small_files(tmp_path):
    (tmp_path / "a.dat").write_bytes(b"tiny")
    (tmp_path / "b.dat").write_bytes(b"tiny")
    root = scan(tmp_path)
    assert find_duplicates_in_tree(root, min_size=1024) == []
