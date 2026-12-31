"""Scores are compared with answers worked out by hand."""
import pytest

from src.checker import check_timetable
from src.csp_solver import solve
from src.loader import load_dataset
from src.models import Dataset, Placement, Room, Section, Session, Teacher
from src.utility import choose_best, improve, soft_scores, utility


@pytest.fixture
def data():
    return Dataset(
        {"R1": Room("R1", "lecture", 50)},
        {"T1": Teacher("T1", "A", frozenset(), frozenset({"Mon1", "Tue1"})),
         "T2": Teacher("T2", "B", frozenset(), frozenset())},   # T2 has no preferences
        {"S1": Section("S1", 40)},
        {"A1": Session("A1", "A", "AI", "S1", "T1", "lecture"),
         "A2": Session("A2", "A", "AI", "S1", "T1", "lecture"),
         "B": Session("B", "B", "DB", "S1", "T2", "lecture")})


def test_scores_by_hand(data):
    timetable = {"A1": Placement("R1", "Mon1"), "A2": Placement("R1", "Mon4"),
                 "B": Placement("R1", "Tue1")}
    scores = soft_scores(data, timetable)
    assert scores["S1"] == 1 / 2              # Mon1 is liked, Mon4 is not, T2 is not counted
    assert scores["S2"] == 3 / 5              # 3 classes, 2 gaps (Mon2, Mon3)
    assert scores["S3"] == 0                  # both AI classes are on Monday
    assert scores["S4"] == pytest.approx(0.8) # 40 students in a room for 50
    # 100 x (0.4 x 0.5 + 0.3 x 0.6 + 0.2 x 0 + 0.1 x 0.8) = 46
    assert utility(data, timetable) == pytest.approx(46)


def test_jumma_break_is_not_a_gap(data):
    timetable = {"A1": Placement("R1", "Fri3"), "B": Placement("R1", "Fri5")}
    assert soft_scores(data, timetable)["S2"] == 1


def test_weights_change_the_choice(data):
    liked = {"A1": Placement("R1", "Mon1"), "A2": Placement("R1", "Tue1"),
             "B": Placement("R1", "Tue5")}
    compact = {"A1": Placement("R1", "Wed1"), "A2": Placement("R1", "Thu1"),
               "B": Placement("R1", "Thu2")}
    only = lambda key: {k: float(k == key) for k in ("S1", "S2", "S3", "S4")}
    assert choose_best(data, [compact, liked], only("S1")) is liked
    assert choose_best(data, [compact, liked], only("S2")) is compact


def test_improve_keeps_rules_and_never_lowers_utility():
    data = load_dataset("data/small")
    first = solve(data).timetable
    better = improve(data, first)
    assert check_timetable(data, better) == []
    assert utility(data, better) > utility(data, first)


def test_total_score_of_a_good_timetable(data):
    timetable = {"A1": Placement("R1", "Mon1"), "A2": Placement("R1", "Tue1"),
                 "B": Placement("R1", "Mon3")}
    # 40 x 1 + 30 x 3/4 + 20 x 1 + 10 x 0.8 = 90.5
    assert utility(data, timetable) == pytest.approx(90.5)
