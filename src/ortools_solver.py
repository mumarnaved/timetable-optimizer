"""Google OR-Tools (CP-SAT) model of the same rules. Used only for comparison."""
import time
from collections import defaultdict

from ortools.sat.python import cp_model

from src.csp_solver import INFEASIBLE, SOLVED, TIMEOUT, SolveResult
from src.domains import build_domains, uses


def solve_ortools(dataset, seed=0, time_limit=60):
    start = time.perf_counter()
    model = cp_model.CpModel()
    chosen, by_use = {}, defaultdict(list)
    for sid, places in build_domains(dataset).items():
        options = []
        for place in places:
            var = model.new_bool_var(f"{sid}_{place.room_id}_{place.start_slot}")
            chosen[sid, place] = var
            options.append(var)
            for used in uses(dataset.sessions[sid], place):
                by_use[used].append(var)
        model.add_exactly_one(options)          # every session gets one place
    for options in by_use.values():
        model.add_at_most_one(options)          # nothing is used twice (H1-H3)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.random_seed = seed
    code = solver.solve(model)
    seconds = time.perf_counter() - start
    if code in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        timetable = {sid: place for (sid, place), var in chosen.items() if solver.value(var)}
        return SolveResult(SOLVED, timetable, seconds=seconds)
    status = INFEASIBLE if code == cp_model.INFEASIBLE else TIMEOUT
    return SolveResult(status, seconds=seconds)
