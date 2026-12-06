import os

from diskscope.cleanup import (
    CleanupReport,
    _measure,
    known_temp_locations,
    scan_cleanup_candidates,
)


def test_measure_counts_files_recursively(tmp_path):
    (tmp_path / "a.tmp").write_bytes(b"x" * 300)
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.tmp").write_bytes(b"y" * 200)
    file_count, total_size, errors = _measure(tmp_path)
    assert file_count == 2
    assert total_size == 500
    assert errors == []


def test_known_temp_locations_deduplicates(monkeypatch):
    shared = os.path.join(os.sep, "shared", "temp")
    monkeypatch.setenv("TEMP", shared)
    monkeypatch.setenv("TMP", shared)
    locations = known_temp_locations()
    keys = [os.path.normcase(str(path)) for _, path in locations]
    assert len(keys) == len(set(keys))


def test_scan_cleanup_candidates_measures_known_location(tmp_path, monkeypatch):
    temp = tmp_path / "temp"
    temp.mkdir()
    (temp / "junk.tmp").write_bytes(b"x" * 500)
    monkeypatch.setattr(
        "diskscope.cleanup.known_temp_locations",
        lambda *, include_browser_caches=False: [("User TEMP", temp)],
    )
    report = scan_cleanup_candidates()
    assert isinstance(report, CleanupReport)
    assert report.candidate_count == 1
    assert report.reclaimable_bytes == 500
    location = report.locations[0]
    assert location.exists
    assert location.file_count == 1
    assert location.total_size == 500
