"""The utility-based agent that connects every part (see PEAS in SPEC.md)."""
from dataclasses import dataclass

from src.checker import check_timetable
from src.csp_solver import SOLVED, solve
from src.loader import load_dataset
from src.repair import apply_disruption, move_cost, repair, Move, RepairResult
from src.utility import WEIGHTS, choose_best, improve, utility


@dataclass
class Plan:
    status: str              # "solved", "repaired", "rebuilt", "infeasible" or "timed out"
    message: str
    result: object = None    # details from the solver or the repair


class TimetableAgent:
    def __init__(self, dataset, weights=WEIGHTS):
        self.dataset, self.weights = dataset, weights
        self.timetable = {}

    @classmethod
    def from_folder(cls, folder, weights=WEIGHTS):
        """Sensor: reads the CSV files."""
        return cls(load_dataset(folder), weights)

    def make_timetable(self, candidates=5, seed=0, time_limit=60):
        """Goal: no clashes. Utility: choose and improve the best candidate."""
        found = []
        for n in range(candidates):
            result = solve(self.dataset, seed=f"{seed}/{n}", time_limit=time_limit)
            if result.status != SOLVED:
                break
            found.append(result.timetable)
        if not found:
            return Plan(result.status, result.reason, result)
        best = improve(self.dataset, choose_best(self.dataset, found, self.weights), self.weights)
        self._accept(self.dataset, best)
        return Plan(SOLVED, f"best of {len(found)} timetables, "
                            f"utility {utility(self.dataset, best, self.weights):.1f}/100", result)

    def handle_disruption(self, disruption, heuristic="h2", node_limit=200_000):
        """Percept: a room or teacher is unavailable. Action: the cheapest repair."""
        changed = apply_disruption(self.dataset, disruption)
        result = repair(self.dataset, self.timetable, disruption, heuristic, node_limit)
        if result.status == "repaired":
            self._accept(changed, result.timetable)
            message = (f"{len(result.moves)} class(es) moved, cost {result.cost}" if result.moves
                       else "no class was affected, so nothing moved")
            return Plan("repaired", message, result)

        why = result.status
        rebuilt = solve(changed)            # too hard to repair: start again
        if rebuilt.status != SOLVED:
            return Plan(rebuilt.status, f"repair: {why}; new timetable: {rebuilt.reason}", rebuilt)
        new = improve(changed, rebuilt.timetable, self.weights)
        moves = [Move(sid, old, new[sid], move_cost(old, new[sid]), "new timetable")
                 for sid, old in sorted(self.timetable.items()) if new[sid] != old]
        self._accept(changed, new)
        return Plan("rebuilt", f"A* repair: {why}. Made a new timetable; {len(moves)} classes moved",
                    RepairResult("rebuilt", new, moves, sum(m.cost for m in moves),
                                 result.generated, result.expanded, result.seconds))

    def _accept(self, dataset, timetable):
        """Never keeps a timetable that the independent checker rejects."""
        problems = check_timetable(dataset, timetable)
        if problems:
            raise RuntimeError(f"solver bug: {problems[0].message}")
        self.dataset, self.timetable = dataset, timetable
