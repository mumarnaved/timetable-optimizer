"""Our own CSP solver: backtracking with MRV, LCV and forward checking.

Variable = session, value = place (room + start slot), constraints = H1-H8.
"""
import random
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from src.domains import build_domains, uses
from src.models import ALL_SLOTS, BLOCKED_SLOTS, LAB_START_NUMBERS

SOLVED, INFEASIBLE, TIMEOUT = "solved", "infeasible", "timed out"


@dataclass
class SolveResult:
    status: str
    timetable: dict = field(default_factory=dict)
    nodes: int = 0
    backtracks: int = 0
    seconds: float = 0.0
    reason: str = ""


class _OutOfTime(Exception):
    pass


class _OutOfNodes(Exception):
    pass


def find_shortage(dataset, domains):
    """Quick counting checks that prove no timetable exists. Returns a reason or ''."""
    for session_id, places in domains.items():
        if not places:
            return f"{session_id} has no allowed room and slot"

    need = Counter()
    for s in dataset.sessions.values():
        length = 2 if s.type == "lab" else 1
        need["teacher", s.teacher_id] += length
        need["section", s.section_id] += length
    open_slots = [s for s in ALL_SLOTS if s not in BLOCKED_SLOTS]
    for (kind, who), slots in need.items():
        away = dataset.teachers[who].unavailable if kind == "teacher" else frozenset()
        free = sum(s not in away for s in open_slots)
        if slots > free:
            return f"{kind} {who} needs {slots} slots but has only {free}"

    for kind in ("lecture", "lab"):
        sizes = [dataset.sections[s.section_id].student_count
                 for s in dataset.sessions.values() if s.type == kind]
        for size in sorted(set(sizes)):
            wanted = sum(n >= size for n in sizes)
            places = sum(_starts(room, kind, open_slots) for room in dataset.rooms.values()
                         if room.type == kind and room.capacity >= size)
            if wanted > places:
                return (f"{wanted} {kind} sessions need a {kind} room for {size}+ students, "
                        f"but only {places} places exist")
    return ""


def _starts(room, kind, open_slots):
    free = {s for s in open_slots if s not in room.unavailable}
    if kind == "lecture":
        return len(free)
    return sum(int(s[3:]) in LAB_START_NUMBERS and f"{s[:3]}{int(s[3:]) + 1}" in free
               for s in free)


class _Search:
    def __init__(self, dataset, domains, mrv, lcv, forward, seed, deadline, node_limit):
        self.mrv, self.lcv, self.forward = mrv, lcv, forward
        self.deadline, self.node_limit = deadline, node_limit
        self.nodes = self.backtracks = 0
        self.assigned = {}
        self.used = set()
        rng = random.Random(seed)

        self.order = list(domains)
        self.uses = {}                       # (session, place) -> what it occupies
        self.live = {}                       # session -> places still possible
        self.by_use = defaultdict(dict)      # occupied thing -> its (session, place) options
        for sid, places in domains.items():
            places = list(places)
            rng.shuffle(places)
            self.live[sid] = dict.fromkeys(places)
            for place in places:
                self.uses[sid, place] = uses(dataset.sessions[sid], place)
                for u in self.uses[sid, place]:
                    self.by_use[u][sid, place] = None
        if mrv:
            rng.shuffle(self.order)          # MRV ties are broken by this order
        self.unassigned = dict.fromkeys(self.order)

    def legal(self, sid):
        """Places that do not clash with the sessions placed so far."""
        if self.forward:
            return list(self.live[sid])      # forward checking already removed clashes
        return [p for p in self.live[sid] if self.used.isdisjoint(self.uses[sid, p])]

    def pick_session(self):
        if not self.mrv:
            return next(iter(self.unassigned))
        if self.forward:
            return min(self.unassigned, key=lambda s: len(self.live[s]))
        return min(self.unassigned, key=lambda s: len(self.legal(s)))

    def order_places(self, sid, places):
        if not self.lcv:
            return places
        def blocked(place):
            """How many options of other sessions this place would remove."""
            return sum(1 for u in self.uses[sid, place] for other, _ in self.by_use[u]
                       if other != sid and other in self.unassigned)
        return sorted(places, key=blocked)

    def prune(self, sid, place):
        """Forward checking. Returns (removed options, does everyone still have one?)."""
        removed = []
        for u in self.uses[sid, place]:
            for option in list(self.by_use[u]):
                other, other_place = option
                if other == sid or other not in self.unassigned:
                    continue
                if other_place in self.live[other]:
                    del self.live[other][other_place]
                    for used in self.uses[option]:
                        self.by_use[used].pop(option, None)
                    removed.append(option)
                    if not self.live[other]:
                        return removed, False
        return removed, True

    def restore(self, removed):
        for option in reversed(removed):
            self.live[option[0]][option[1]] = None
            for used in self.uses[option]:
                self.by_use[used][option] = None

    def run(self):
        if not self.unassigned:
            return True
        sid = self.pick_session()
        del self.unassigned[sid]
        for place in self.order_places(sid, self.legal(sid)):
            if time.perf_counter() > self.deadline:
                raise _OutOfTime
            if self.nodes >= self.node_limit:
                raise _OutOfNodes
            self.nodes += 1
            self.assigned[sid] = place
            self.used.update(self.uses[sid, place])
            removed, possible = self.prune(sid, place) if self.forward else ([], True)
            if possible and self.run():
                return True
            self.restore(removed)
            self.used.difference_update(self.uses[sid, place])
            del self.assigned[sid]
        self.backtracks += 1
        self.unassigned[sid] = None
        return False


def solve(dataset, seed=0, time_limit=60, mrv=True, lcv=True, forward=True, restarts=True):
    """Finds one timetable that respects every hard rule.

    With restarts, a search that is stuck stops after a node limit and starts again in a
    new random order. The limit doubles each time, so a full search is still possible.
    """
    start = time.perf_counter()
    domains = build_domains(dataset)
    reason = find_shortage(dataset, domains)
    if reason:
        return SolveResult(INFEASIBLE, reason=reason, seconds=time.perf_counter() - start)

    nodes = backtracks = attempt = 0
    node_limit = 5 * len(domains) if restarts else float("inf")
    timetable = {}
    while True:
        # Text seeds keep the attempts of seed 1 and seed 2 different from each other.
        search = _Search(dataset, domains, mrv, lcv, forward, f"{seed}-{attempt}",
                         start + time_limit, node_limit)
        try:
            if search.run():
                status, reason, timetable = SOLVED, "", dict(search.assigned)
            else:
                status, reason = INFEASIBLE, "every possibility was tried"
        except _OutOfTime:
            status, reason = TIMEOUT, f"no timetable found in {time_limit} seconds"
        except _OutOfNodes:
            status = None
        nodes += search.nodes
        backtracks += search.backtracks
        if status:
            return SolveResult(status, timetable, nodes, backtracks,
                               time.perf_counter() - start, reason)
        attempt += 1
        node_limit *= 2
