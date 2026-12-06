import pytest

from diskscope.formatting import human_size, parse_size


def test_human_size_bytes():
    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"


def test_human_size_binary_units():
    assert human_size(1024) == "1.0 KiB"
    assert human_size(1024**2) == "1.0 MiB"
    assert human_size(1536) == "1.5 KiB"


def test_human_size_negative():
    assert human_size(-2048) == "-2.0 KiB"


def test_parse_size_variants():
    assert parse_size("1024") == 1024
    assert parse_size("1KB") == 1024
    assert parse_size("1KiB") == 1024
    assert parse_size("1MB") == 1024**2
    assert parse_size("2 GiB") == 2 * 1024**3


@pytest.mark.parametrize("bad", ["", "abc", "10XB"])
def test_parse_size_errors(bad):
    with pytest.raises(ValueError):
        parse_size(bad)
