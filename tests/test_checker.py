"""Each test breaks one rule on purpose and expects the checker to notice."""
import pytest

from src.checker import check_timetable
from src.loader import load_dataset, load_timetable
from src.models import Dataset, Placement, Room, Section, Session, Teacher
from main import main


@pytest.fixture
def data():
    return Dataset(
        rooms={"R1": Room("R1", "lecture", 50), "R2": Room("R2", "lecture", 50),
               "R3": Room("R3", "lecture", 20), "L1": Room("L1", "lab", 50)},
        teachers={"T1": Teacher("T1", "A", frozenset({"Tue1"}), frozenset()),
                  "T2": Teacher("T2", "B", frozenset(), frozenset())},
        sections={"S1": Section("S1", 40), "S2": Section("S2", 40)},
        sessions={"A": Session("A", "A", "AI", "S1", "T1", "lecture"),
                  "B": Session("B", "B", "AI", "S2", "T2", "lecture"),
                  "C": Session("C", "C", "DB", "S1", "T2", "lecture"),
                  "D": Session("D", "D", "DB", "S2", "T1", "lecture"),
                  "LAB": Session("LAB", "LAB", "AI", "S1", "T1", "lab")})


@pytest.fixture
def good():
    return {"A": Placement("R1", "Mon1"), "B": Placement("R2", "Mon1"),
            "C": Placement("R1", "Mon2"), "D": Placement("R2", "Mon2"),
            "LAB": Placement("L1", "Mon3")}


def rules(data, timetable):
    return {v.rule for v in check_timetable(data, timetable)}


def test_good_timetable_passes(data, good):
    assert check_timetable(data, good) == []


@pytest.mark.parametrize("session, room, slot, rule", [
    ("B", "R1", "Mon1", "H1"),
    ("C", "R1", "Mon1", "H1"),
    ("D", "R3", "Mon1", "H2"),
    ("C", "R3", "Mon1", "H3"),
    ("A", "R3", "Wed1", "H4"),
    ("A", "L1", "Wed1", "H5"),
    ("A", "R1", "Tue1", "H6"),
    ("A", "R1", "Fri4", "H7"),
    ("LAB", "L1", "Fri3", "H7"),
    ("LAB", "L1", "Wed2", "H8"),
    ("LAB", "L1", "Wed6", "H8"),
    ("A", "R9", "Wed1", "UNKNOWN"),
    ("A", "R1", "Sun1", "UNKNOWN"),
])
def test_each_broken_rule_is_found(data, good, session, room, slot, rule):
    good[session] = Placement(room, slot)
    assert rule in rules(data, good)


def test_closed_room_is_found(data, good):
    data.rooms["R1"] = Room("R1", "lecture", 50, frozenset({"Mon1"}))
    assert rules(data, good) == {"H6"}


def test_second_slot_of_a_lab_is_checked(data, good):
    good["A"] = Placement("R1", "Mon4")
    assert rules(data, good) == {"H2", "H3"}


def test_missing_session_is_found(data, good):
    del good["A"]
    assert rules(data, good) == {"MISSING"}


def test_example_files():
    data = load_dataset("data/small")
    assert check_timetable(data, load_timetable("examples/small_valid.csv")) == []
    assert "H1" in rules(data, load_timetable("examples/small_clash.csv"))


def test_command_line_exit_codes(capsys):
    assert main(["check", "data/small", "examples/small_valid.csv"]) == 0
    assert main(["check", "data/small", "examples/small_clash.csv"]) == 1
    assert main(["info", "data/nothing"]) == 2
    assert "file not found" in capsys.readouterr().err
