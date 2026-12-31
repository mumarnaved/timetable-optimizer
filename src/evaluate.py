"""Runs every experiment. All numbers in docs/EVALUATION.md come from here.

Run: python -m src.evaluate          (takes several minutes)
"""
import csv
import random
import tempfile
import time
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.agent import TimetableAgent
from src.checker import check_timetable
from src.csp_solver import SOLVED, solve
from src.generate_data import SIZES, generate
from src.greedy import greedy_timetable
from src.loader import load_dataset
from src.models import ALL_SLOTS, DAYS
from src.ortools_solver import solve_ortools
from src.repair import HEURISTICS, Disruption, apply_disruption, find_displaced, repair
from src.utility import WEIGHTS, choose_best, soft_scores, utility

OUT = Path("results")
SEEDS = range(1, 11)
TIME_LIMIT = 10
NODE_LIMIT = 100_000
SOLVERS = {
    "Plain backtracking": dict(mrv=False, lcv=False, forward=False, restarts=False),
    "+ MRV": dict(lcv=False, forward=False, restarts=False),
    "+ LCV": dict(forward=False, restarts=False),
    "+ forward checking": dict(restarts=False),
    "+ restarts (full solver)": {},
}
WEIGHT_SETS = {
    "Default": WEIGHTS,
    "Teachers first": {"S1": 0.7, "S2": 0.1, "S3": 0.1, "S4": 0.1},
    "Students first": {"S1": 0.1, "S2": 0.7, "S3": 0.1, "S4": 0.1},
    "Course spread first": {"S1": 0.1, "S2": 0.1, "S3": 0.7, "S4": 0.1},
}


def make_dataset(size, seed):
    with tempfile.TemporaryDirectory() as folder:
        generate(folder, *SIZES[size], seed=seed)
        return load_dataset(folder)


def branching_factor(generated, depth):
    """Solves N + 1 = 1 + b* + b*^2 + ... + b*^d by halving the interval."""
    if depth == 0:
        return None
    low, high = 0.0, float(generated) + 1
    for _ in range(100):
        middle = (low + high) / 2
        if sum(middle ** i for i in range(1, depth + 1)) < generated:
            low = middle
        else:
            high = middle
    return high


def generation():
    """Greedy, our solver, our full agent and OR-Tools on 10 random universities per size."""
    for size in ("small", "medium", "large", "tight"):
        for seed in SEEDS:
            data = make_dataset(size, seed)

            def row(method, timetable, seconds, status):
                rules = [v for v in check_timetable(data, timetable) if v.rule != "MISSING"]
                complete = len(timetable) == len(data.sessions)
                return dict(size=size, seed=seed, method=method, status=status,
                            unplaced=len(data.sessions) - len(timetable), clashes=len(rules),
                            utility=round(utility(data, timetable), 2) if complete else "",
                            seconds=round(seconds, 3))

            start = time.perf_counter()
            timetable, unplaced = greedy_timetable(data)
            yield row("Greedy", timetable, time.perf_counter() - start,
                      "incomplete" if unplaced else SOLVED)
            result = solve(data, seed, TIME_LIMIT)
            yield row("Our CSP solver", result.timetable, result.seconds, result.status)
            agent = TimetableAgent(data)
            start = time.perf_counter()
            plan = agent.make_timetable(seed=seed, time_limit=TIME_LIMIT)
            yield row("Our full agent", agent.timetable, time.perf_counter() - start, plan.status)
            result = solve_ortools(data, seed, TIME_LIMIT)
            yield row("OR-Tools", result.timetable, result.seconds, result.status)


def solver_features():
    """Which part of the CSP solver matters? 10 random tight universities."""
    for seed in SEEDS:
        data = make_dataset("tight", seed)
        for name, options in SOLVERS.items():
            r = solve(data, seed, TIME_LIMIT, **options)
            yield dict(seed=seed, solver=name, status=r.status, nodes=r.nodes,
                       backtracks=r.backtracks, seconds=round(r.seconds, 3))


def repairs():
    """UCS, A* with h1, A* with h2, and solving again, on 10 disruptions per size."""
    for size in ("small", "medium", "tight"):
        for seed in SEEDS:
            rng = random.Random(seed)
            for attempt in range(20):       # skip a random university we cannot solve in time
                data = make_dataset(size, seed + 100 * attempt)
                agent = TimetableAgent(data)
                if agent.make_timetable(candidates=1, time_limit=TIME_LIMIT).status == SOLVED:
                    break
            old, displaced = agent.timetable, ()
            while not displaced:
                kind = rng.choice(("room", "teacher"))
                target = rng.choice(list(data.rooms if kind == "room" else data.teachers))
                day = rng.choice(DAYS)
                disruption = Disruption(kind, target, frozenset(s for s in ALL_SLOTS if s[:3] == day))
                displaced = find_displaced(data, old, disruption)
            changed = apply_disruption(data, disruption)
            info = dict(size=size, seed=seed, disruption=f"{kind} {target} {day}",
                        displaced=len(displaced))
            for name in HEURISTICS:
                r = repair(data, old, disruption, name, NODE_LIMIT)
                done = r.status == "repaired"
                assert not done or not check_timetable(changed, r.timetable)
                b = branching_factor(r.generated, len(r.moves)) if done else None
                yield dict(info, method={"zero": "UCS (h = 0)", "h1": "A* h1", "h2": "A* h2"}[name],
                           status=r.status, moved=len(r.moves) if done else "",
                           cost=r.cost if done else "", generated=r.generated, expanded=r.expanded,
                           b_star=round(b, 2) if b else "",
                           utility=round(utility(data, r.timetable), 2) if done else "",
                           seconds=round(r.seconds, 4))
            r = solve(changed, seed, TIME_LIMIT)
            done = r.status == SOLVED
            yield dict(info, method="Solve again", status=r.status,
                       moved=sum(old[s] != r.timetable[s] for s in old) if done else "",
                       cost="", generated="", expanded="", b_star="",
                       utility=round(utility(data, r.timetable), 2) if done else "",
                       seconds=round(r.seconds, 4))


def weight_choices():
    """Does the preferred timetable change with the weights? 10 candidates, medium dataset."""
    data = load_dataset("data/medium")
    candidates = [solve(data, seed).timetable for seed in SEEDS]
    for name, weights in WEIGHT_SETS.items():
        best = choose_best(data, candidates, weights)
        yield dict(weights=name, chosen=candidates.index(best) + 1,
                   **{k: round(v, 3) for k, v in soft_scores(data, best).items()})


def save(name, rows):
    rows = list(rows)
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")
    return rows


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def groups(rows, *keys):
    found = {}
    for r in rows:
        found.setdefault(tuple(r[k] for k in keys), []).append(r)
    return found.items()


def average(rows, key, digits=1):
    values = [r[key] for r in rows if r[key] != ""]
    return f"{mean(values):.{digits}f}" if values else "-"


def summarise(gen, features, fixes, weights):
    parts = ["# Measured results", "Created by `python -m src.evaluate`. Do not edit by hand."]
    parts += ["## Generation", table(
        ("Size", "Method", "Complete timetables", "Classes left out (total)", "Clashes",
         "Mean utility", "Mean seconds", "Worst seconds"),
        [(size, method, f"{sum(r['status'] == SOLVED for r in rs)}/{len(rs)}",
          sum(r["unplaced"] for r in rs) if method == "Greedy" else "-",
          sum(r["clashes"] for r in rs), average(rs, "utility"), average(rs, "seconds", 2),
          f"{max(r['seconds'] for r in rs):.2f}") for (size, method), rs in groups(gen, "size", "method")])]
    parts += ["## Solver features", table(
        ("Solver", "Solved", "Mean nodes", "Worst nodes", "Mean seconds"),
        [(name, f"{sum(r['status'] == SOLVED for r in rs)}/{len(rs)}", average(rs, "nodes", 0),
          max(r["nodes"] for r in rs), average(rs, "seconds", 2))
         for (name,), rs in groups(features, "solver")])]

    solved_by_all = {(r["size"], r["seed"]) for r in fixes} - {
        (r["size"], r["seed"]) for r in fixes if r["status"] not in ("repaired", SOLVED)}
    parts += ["## Repair", f"Means use the {len(solved_by_all)} of 30 cases that every method finished.",
              table(("Method", "Finished", "Mean classes moved", "Mean cost", "Mean nodes generated",
                     "Mean b*", "Mean utility", "Mean seconds"),
                    [(name, f"{sum(r['status'] in ('repaired', SOLVED) for r in rs)}/{len(rs)}",
                      *(average([r for r in rs if (r["size"], r["seed"]) in solved_by_all], k, d)
                        for k, d in (("moved", 1), ("cost", 1), ("generated", 0), ("b_star", 2),
                                     ("utility", 1), ("seconds", 3))))
                     for (name,), rs in groups(fixes, "method")])]
    parts += ["## Weights", table(("Weights", "Chosen timetable", "S1", "S2", "S3", "S4"),
                                  [tuple(r.values()) for r in weights])]
    (OUT / "summary.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return solved_by_all


def bar_chart(name, title, labels, values, xlabel, log=False):
    figure, axes = plt.subplots(figsize=(8, 0.6 * len(labels) + 1.6))
    bars = axes.barh(labels, values, color="#2f6db3")
    axes.bar_label(bars, [f"{v:,.0f}" for v in values], padding=4)
    axes.invert_yaxis()
    axes.set_title(title, loc="left")
    axes.set_xlabel(xlabel)
    if log:
        axes.set_xscale("log")
    axes.spines[["top", "right"]].set_visible(False)
    axes.margins(x=0.15)
    figure.tight_layout()
    figure.savefig(OUT / f"{name}.png", dpi=150)
    plt.close(figure)


def charts(gen, features, fixes, solved_by_all):
    done = [r for r in gen if r["size"] == "medium"]
    data = {m: mean(r["utility"] for r in rs if r["utility"] != "")
            for (m,), rs in groups(done, "method") if any(r["utility"] != "" for r in rs)}
    bar_chart("utility", "Mean utility on 10 medium universities", list(data), list(data.values()),
              "Utility out of 100 (complete timetables only)")
    data = {n: sum(r["status"] == SOLVED for r in rs) for (n,), rs in groups(features, "solver")}
    bar_chart("solver_features", f"Tight universities solved in {TIME_LIMIT} seconds, out of 10",
              list(data), list(data.values()), "Solved")
    data = {n: mean(r["generated"] for r in rs if (r["size"], r["seed"]) in solved_by_all)
            for (n,), rs in groups(fixes, "method") if n != "Solve again"}
    bar_chart("repair_nodes", "Mean nodes generated to find the same cheapest repair",
              list(data), list(data.values()), "Nodes generated (log scale)", log=True)


def main():
    OUT.mkdir(exist_ok=True)
    features = save("solver_features", solver_features())
    fixes = save("repair", repairs())
    weights = save("weights", weight_choices())
    gen = save("generation", generation())
    charts(gen, features, fixes, summarise(gen, features, fixes, weights))
    print("Done. See results/summary.md")


if __name__ == "__main__":
    main()
