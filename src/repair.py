"""Repairs a timetable after a disruption with A* search.

State  = which sessions are displaced + which sessions were moved, and where to.
Action = place one displaced session. Sessions in its way become displaced.
Goal   = nobody is displaced.
"""
import heapq
import itertools
import time
from dataclasses import dataclass, field, replace

from src.domains import build_domains, uses
from src.models import ALL_SLOTS, Dataset, occupied_slots

ROOM_CHANGE, SLOT_CHANGE, DAY_CHANGE = 1, 2, 3
HEURISTICS = ("zero", "h1", "h2")  # "zero" makes A* behave as uniform-cost search


@dataclass(frozen=True)
class Disruption:
    kind: str                     # "room" or "teacher"
    target: str                   # its id
    slots: frozenset = frozenset(ALL_SLOTS)


@dataclass(frozen=True)
class Move:
    session_id: str
    old: object
    new: object
    cost: int
    reason: str


@dataclass
class RepairResult:
    status: str                   # "repaired", "impossible" or "limit reached"
    timetable: dict = field(default_factory=dict)
    moves: list = field(default_factory=list)
    cost: int = 0
    generated: int = 0
    expanded: int = 0
    seconds: float = 0.0


def apply_disruption(dataset, disruption):
    """Returns a copy of the dataset in which the room or teacher is unavailable."""
    rooms, teachers = dict(dataset.rooms), dict(dataset.teachers)
    group = {"room": rooms, "teacher": teachers}[disruption.kind]
    item = group[disruption.target]
    group[disruption.target] = replace(item, unavailable=item.unavailable | disruption.slots)
    return Dataset(rooms, teachers, dataset.sections, dataset.sessions)


def move_cost(old, new):
    if old.start_slot == new.start_slot:
        return ROOM_CHANGE
    if old.start_slot[:3] == new.start_slot[:3]:
        return SLOT_CHANGE
    return DAY_CHANGE


def find_displaced(dataset, timetable, disruption):
    """Sessions that use the unavailable room or teacher at the affected times."""
    displaced = set()
    for sid, place in timetable.items():
        session = dataset.sessions[sid]
        target = place.room_id if disruption.kind == "room" else session.teacher_id
        if target == disruption.target and disruption.slots.intersection(
                occupied_slots(session.type, place.start_slot)):
            displaced.add(sid)
    return displaced


class RepairProblem:
    def __init__(self, dataset, timetable, disruption):
        self.sessions = dataset.sessions
        self.old = timetable
        self.start = (frozenset(find_displaced(dataset, timetable, disruption)), frozenset())
        self.direct = self.start[0]
        # Allowed moves of each session, cheapest first. Staying in place is not a move.
        self.options = {}
        for sid, places in build_domains(apply_disruption(dataset, disruption)).items():
            old = timetable[sid]
            self.options[sid] = sorted(
                ((move_cost(old, p), p) for p in places if p != old),
                key=lambda option: (option[0], option[1].start_slot, option[1].room_id))
        self.owner = {u: sid for sid, p in timetable.items() for u in uses(self.sessions[sid], p)}

    def h(self, state, heuristic):
        displaced, _ = state
        if heuristic == "zero":
            return 0
        if heuristic == "h1":                       # each one costs at least 1
            return len(displaced)
        return sum(self.options[s][0][0] for s in displaced)   # h2: its cheapest allowed move

    def successors(self, state):
        """Yields (step cost, next state).

        Every displaced session must be placed at some point, so we always take the first
        one by name. Trying them in every order would only repeat the same timetables.
        """
        displaced, moved = state
        sid = min(displaced)
        moved_ids = {m for m, _ in moved}
        fixed = {u for m, place in moved for u in uses(self.sessions[m], place)}
        for cost, place in self.options[sid]:
            wanted = uses(self.sessions[sid], place)
            if not fixed.isdisjoint(wanted):
                continue                            # a moved session cannot move again
            in_the_way = {self.owner[u] for u in wanted if u in self.owner}
            in_the_way -= displaced | moved_ids
            if all(self.options[other] for other in in_the_way):
                yield cost, ((displaced - {sid}) | in_the_way, moved | {(sid, place)})


def repair(dataset, timetable, disruption, heuristic="h2", node_limit=200_000):
    """Finds the cheapest repair. f(n) = g(n) + h(n)."""
    if heuristic not in HEURISTICS:
        raise ValueError(f"heuristic must be one of {HEURISTICS}")
    begin = time.perf_counter()
    problem = RepairProblem(dataset, timetable, disruption)
    result = RepairResult("impossible")
    if all(problem.options[s] for s in problem.direct):
        _search(problem, heuristic, node_limit, result)
    result.seconds = time.perf_counter() - begin
    return result


def _search(problem, heuristic, node_limit, result):
    ticket = itertools.count()                      # keeps equal entries in a fixed order
    h = problem.h(problem.start, heuristic)
    frontier = [(h, h, next(ticket), 0, problem.start)]
    best_g = {problem.start: 0}
    explored = set()
    while frontier:
        _, _, _, g, state = heapq.heappop(frontier)
        if state in explored:
            continue
        if not state[0]:                            # goal: nobody is displaced
            _finish(problem, state, g, result)
            return
        explored.add(state)
        result.expanded += 1
        for cost, new_state in problem.successors(state):
            new_g = g + cost
            if new_state in explored or new_g >= best_g.get(new_state, float("inf")):
                continue
            result.generated += 1
            if result.generated > node_limit:
                result.status = "limit reached"
                return
            best_g[new_state] = new_g
            h = problem.h(new_state, heuristic)
            heapq.heappush(frontier, (new_g + h, h, next(ticket), new_g, new_state))


def _finish(problem, state, g, result):
    result.status, result.cost = "repaired", g
    result.timetable = {**problem.old, **dict(state[1])}
    for sid, new in sorted(state[1]):
        old = problem.old[sid]
        reason = "disruption" if sid in problem.direct else "made space for another class"
        result.moves.append(Move(sid, old, new, move_cost(old, new), reason))
