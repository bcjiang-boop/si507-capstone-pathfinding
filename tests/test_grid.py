import pytest

from pathing.grid import GridMap

SAMPLE = "type octile\nheight 3\nwidth 4\nmap\n..T.\n.@..\nG.SW\n"


def write(tmp_path, text):
    p = tmp_path / "t.map"
    p.write_text(text)
    return str(p)


def test_load_size_and_count(tmp_path):
    g = GridMap.from_file(write(tmp_path, SAMPLE))
    assert (g.width, g.height) == (4, 3)
    # blocked: T, @, W -> 12 - 3 = 9 passable
    assert g.passable_count() == 9


def test_passable_and_bounds(tmp_path):
    g = GridMap.from_file(write(tmp_path, SAMPLE))
    assert g.is_passable(0, 0)
    assert not g.is_passable(2, 0)      # tree
    assert not g.is_passable(-1, 0)     # out of bounds
    assert not g.is_passable(4, 0)
    assert g.is_passable(2, 2)          # swamp


def test_crlf_line_endings(tmp_path):
    g = GridMap.from_file(write(tmp_path, SAMPLE.replace("\n", "\r\n")))
    assert g.width == 4 and g.passable_count() == 9


def test_bad_header_rejected(tmp_path):
    with pytest.raises(ValueError):
        GridMap.from_file(write(tmp_path, "nonsense\n"))


def test_size_mismatch_rejected(tmp_path):
    with pytest.raises(ValueError):
        GridMap.from_file(write(tmp_path, SAMPLE.replace("width 4", "width 5")))
