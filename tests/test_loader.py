import shutil

import pytest

from src.generate_data import SIZES, generate
from src.loader import DataError, load_dataset


@pytest.fixture
def folder(tmp_path):
    shutil.copytree("data/small", tmp_path / "small")
    return tmp_path / "small"


@pytest.mark.parametrize("name, lectures, labs", [
    ("small", 30, 6), ("medium", 90, 18), ("large", 180, 36), ("tight", 40, 8), ("impossible", 30, 6)])
def test_dataset_sizes_match_spec(name, lectures, labs):
    kinds = [s.type for s in load_dataset(f"data/{name}").sessions.values()]
    assert (kinds.count("lecture"), kinds.count("lab")) == (lectures, labs)


@pytest.mark.parametrize("file, old, new, message", [
    ("classes.csv", "T01", "T99", r"classes.csv row \d+: unknown teacher_id 'T99'"),
    ("classes.csv", "S01", "S99", r"classes.csv row 2: unknown section_id 'S99'"),
    ("rooms.csv", "60", "big", r"rooms.csv row 2: capacity must be"),
    ("rooms.csv", "R02", "R01", r"rooms.csv row 3: duplicate room_id 'R01'"),
    ("rooms.csv", "capacity", "seats", r"rooms.csv: missing column\(s\) capacity"),
    ("teachers.csv", "Mon1", "Sun1", r"teachers.csv row \d+: unknown slot 'Sun1'"),
    ("classes.csv", "Artificial Intelligence", "", r"classes.csv row 2: course is empty"),
])
def test_bad_data_names_the_file_and_row(folder, file, old, new, message):
    path = folder / file
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))
    with pytest.raises(DataError, match=message):
        load_dataset(folder)


def test_missing_file(folder):
    (folder / "rooms.csv").unlink()
    with pytest.raises(DataError, match="rooms.csv: file not found"):
        load_dataset(folder)


def test_same_seed_gives_same_data(tmp_path):
    generate(tmp_path, *SIZES["small"])
    for name in ("rooms", "teachers", "sections", "classes"):
        assert (tmp_path / f"{name}.csv").read_text() == open(f"data/small/{name}.csv").read()
