import itertools

import pytest

from src.checker import check_timetable
from src.csp_solver import solve
from src.domains import uses
from src.loader import load_dataset
from src.models import ALL_SLOTS, Dataset, Placement, Room, Section, Session, Teacher
from src.repair import Disruption, RepairProblem, apply_disruption, repair

MONDAY = frozenset(s for s in ALL_SLOTS if s.startswith("Mon"))


@pytest.fixture(scope="module")
def small():
    data = load_dataset("data/small")
    return data, solve(data).timetable


@pytest.mark.parametrize("kind, target", [
    ("room", "R01"), ("room", "R02"), ("room", "L01"), ("teacher", "T01"), ("teacher", "T03")])
def test_repair_is_valid(small, kind, target):  # T3, T4
    data, timetable = small
    disruption = Disruption(kind, target, MONDAY)
    result = repair(data, timetable, disruption)
    assert result.status == "repaired"
    assert check_timetable(apply_disruption(data, disruption), result.timetable) == []
    changed = {s for s in timetable if timetable[s] != result.timetable[s]}
    assert changed == {m.session_id for m in result.moves}
    assert result.cost == sum(m.cost for m in result.moves)


def crowded():
    """Four slots are open, and moving A forces another class to move as well."""
    open_slots = {"Mon1", "Mon2", "Tue1", "Tue2"}
    away = frozenset(ALL_SLOTS) - open_slots
    data = Dataset(
        {"R1": Room("R1", "lecture", 50)},
        {"T1": Teacher("T1", "", away | {"Tue2"}, frozenset()),
         "T2": Teacher("T2", "", away, frozenset()),
         "T3": Teacher("T3", "", away, frozenset())},
        {"S1": Section("S1", 30), "S2": Section("S2", 30), "S3": Section("S3", 30)},
        {"A": Session("A", "A", "A", "S1", "T1", "lecture"),
         "B": Session("B", "B", "B", "S2", "T2", "lecture"),
         "C": Session("C", "C", "C", "S3", "T3", "lecture")})
    timetable = {"A": Placement("R1", "Mon1"), "B": Placement("R1", "Mon2"),
                 "C": Placement("R1", "Tue1")}
    return data, timetable, Disruption("teacher", "T1", frozenset({"Mon1"}))


def cheapest_by_brute_force(data, timetable, disruption):
    problem = RepairProblem(data, timetable, disruption)
    best = None
    choices = [[(0, timetable[s])] * (s not in problem.direct) + problem.options[s]
               for s in timetable]
    for combo in itertools.product(*choices):
        used = [u for s, (_, p) in zip(timetable, combo) for u in uses(data.sessions[s], p)]
        if len(used) == len(set(used)):
            cost = sum(c for c, _ in combo)
            best = cost if best is None else min(best, cost)
    return best


def test_all_searches_find_the_true_lowest_cost():
    case = crowded()
    expected = cheapest_by_brute_force(*case)
    assert expected == 4                        # A moves to Mon2 (2) and B takes Mon1 (2)
    for heuristic in ("zero", "h1", "h2"):
        result = repair(*case, heuristic)
        assert result.cost == expected
        assert {m.session_id for m in result.moves} == {"A", "B"}


def test_same_cost_on_real_data(small):
    data, timetable = small
    for target in ("T01", "T02", "T03"):
        d = Disruption("teacher", target, MONDAY)
        full = [r for h in ("zero", "h1", "h2") if (r := repair(data, timetable, d, h)).status == "repaired"]
        assert len({r.cost for r in full}) == 1


def test_h1_h2_are_admissible_consistent_and_h2_dominates():
    case = crowded()
    problem = RepairProblem(*case)
    todo, edges = [problem.start], {}
    while todo:
        state = todo.pop()
        if state not in edges:
            edges[state] = list(problem.successors(state)) if state[0] else []
            todo += [new for _, new in edges[state]]

    def true_cost(state):
        if not state[0]:
            return 0
        return min((c + true_cost(new) for c, new in edges[state]), default=float("inf"))

    assert len(edges) > 5
    for state in edges:
        h1, h2 = problem.h(state, "h1"), problem.h(state, "h2")
        assert h1 <= h2 <= true_cost(state)
        for cost, new in edges[state]:
            assert h1 <= cost + problem.h(new, "h1")
            assert h2 <= cost + problem.h(new, "h2")


def test_h2_is_larger_when_a_teacher_is_away():
    data, timetable, disruption = crowded()
    problem = RepairProblem(data, timetable, disruption)
    assert (problem.h(problem.start, "h1"), problem.h(problem.start, "h2")) == (1, 2)


def test_node_limit_is_reported(small):
    data, timetable = small
    result = repair(data, timetable, Disruption("room", "R02"), "zero", node_limit=50)
    assert result.status == "limit reached"
    assert result.timetable == {}


def test_nothing_displaced_means_no_moves(small):
    data, timetable = small
    empty = next(s for s in ALL_SLOTS if all(
        (p.room_id, p.start_slot) != ("R01", s) for p in timetable.values()))
    result = repair(data, timetable, Disruption("room", "R01", frozenset({empty})))
    assert (result.status, result.moves) == ("repaired", [])
