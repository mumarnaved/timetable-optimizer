import os
import subprocess
import sys

import pytest

from src.checker import check_timetable
from src.csp_solver import INFEASIBLE, SOLVED, TIMEOUT, solve
from src.greedy import greedy_timetable
from src.loader import load_dataset
from src.models import Dataset, Room, Section, Session, Teacher
from src.ortools_solver import solve_ortools


@pytest.mark.parametrize("name", ["small", "medium", "large", "tight"])  # T1, T2
def test_solution_places_everyone_without_clashes(name):
    data = load_dataset(f"data/{name}")
    result = solve(data, time_limit=60)
    assert result.status == SOLVED
    assert check_timetable(data, result.timetable) == []


@pytest.mark.parametrize("options", [
    {}, {"forward": False}, {"lcv": False, "forward": False},
    {"mrv": False, "lcv": False, "forward": False}, {"restarts": False}])
def test_every_solver_version_is_correct(options):
    data = load_dataset("data/small")
    assert check_timetable(data, solve(data, **options).timetable) == []


def test_impossible_dataset_is_reported(): # T6
    result = solve(load_dataset("data/impossible"))
    assert result.status == INFEASIBLE
    assert "only 29 places" in result.reason


def tiny(rooms, teachers, sessions):
    return Dataset({r: Room(r, "lecture", 50) for r in rooms},
                   {t: Teacher(t, t, away, frozenset()) for t, away in teachers.items()},
                   {"S1": Section("S1", 30), "S2": Section("S2", 30), "S3": Section("S3", 30)},
                   {i: Session(i, i, i, sec, t, "lecture") for i, sec, t in sessions})


def test_full_search_proves_there_is_no_solution():
    """Three teachers share the same two free slots and one room. No counting check sees it."""
    from src.models import ALL_SLOTS
    away = frozenset(ALL_SLOTS) - {"Mon1", "Mon2"}
    data = tiny(["R1"], {"T1": away, "T2": away, "T3": away},
                [("A", "S1", "T1"), ("B", "S2", "T2"), ("C", "S3", "T3")])
    result = solve(data)
    assert result.status == INFEASIBLE
    assert result.reason == "every possibility was tried"
    assert solve_ortools(data).status == INFEASIBLE


def test_time_limit_is_not_called_infeasible():
    result = solve(load_dataset("data/tight"), time_limit=0.2,
                   mrv=False, lcv=False, forward=False, restarts=False)
    assert result.status == TIMEOUT


def test_same_seed_gives_same_timetable():  # T9, also in a new Python process
    data = load_dataset("data/tight")
    assert solve(data, seed=5).timetable == solve(data, seed=5).timetable
    code = ("from src.loader import load_dataset; from src.csp_solver import solve;"
            "print(sorted(solve(load_dataset('data/tight'), seed=5).timetable.items()))")
    outputs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              check=True, env={**os.environ, "PYTHONHASHSEED": n}).stdout
               for n in ("1", "2")}
    assert len(outputs) == 1


def test_greedy_never_clashes_but_can_leave_classes_out():
    data = load_dataset("data/tight")
    timetable, unplaced = greedy_timetable(data)
    assert unplaced
    assert {v.rule for v in check_timetable(data, timetable)} == {"MISSING"}


def test_ortools_agrees_with_our_checker():
    data = load_dataset("data/small")
    assert check_timetable(data, solve_ortools(data).timetable) == []
