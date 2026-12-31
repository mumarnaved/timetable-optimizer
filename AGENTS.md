# Instructions for AI coding agents

## Project

University Timetable Optimizer: a semester project (CCP, option B01) for Introduction to Artificial Intelligence at UMT, by a team of three students. It makes a clash-free timetable (CSP), picks the best one (utility) and repairs it after a disruption (A*).

Read these before changing code:

- `SPEC.md`: problem, rules H1-H8, algorithms and acceptance tests
- `FLOW.md`: how the parts work together
- `docs/REQUIREMENTS.md`: what the teacher marks, and current status
- `docs/CLASS_LINKS.md`: terms taught in class; use the same words when explaining

## Why understanding matters

35 of the 100 marks are an individual viva. The teacher may open any file, ask how it works and request a live change. Code the students cannot explain loses marks, so prefer the simple, readable solution.

## How to work

1. All planned parts are built. Do only the change you were asked for.
2. Before coding, give a short plan in easy English and wait for approval.
3. Write tests with the code. Run `python -m pytest` and show the real result.
4. Run every finished timetable through `src/checker.py`.
5. Update `README.md` status, `docs/REQUIREMENTS.md`, `DECISIONS.md` and `AI_USAGE.md` when the work affects them.
6. Finish by explaining the new code in easy English, then ask the student 3 viva questions about it, one at a time.

## Rules

- Never commit, push, or open a pull request without showing the exact command and getting a yes.
- Each member commits their own work from their own GitHub account. Never set or change the git author to another member, and never backdate or split commits to raise the count.
- Never invent results. Every number in the documents must come from a script in this repository that was really run.
- Leave the "Our corrections" cells in `AI_USAGE.md` and all of `REFLECTION.md` for the students. Ask them what to write; do not make it up.
- The CSP solver and A* repair must be our own code. OR-Tools is only for comparison (`src/ortools_solver.py`).
- `src/checker.py` must not import the solver, and the solver must not import the checker.
- Use synthetic data only. No API keys or secrets.
- Do not weaken or delete a test to make it pass. If a target in `SPEC.md` cannot be met, say so and record it as a limitation.

## Structure and style

- `src/` code, `tests/` tests, `data/` datasets, `examples/` sample timetables, `results/` measured results
- Python 3.10+, standard library first. Add a dependency only when the step names it.
- Small functions, clear names, short docstrings. Comment only what is not obvious.
- After changing the solver, repair or utility, run `python -m src.evaluate` again and update `docs/EVALUATION.md`.
- A placement stores the room and start slot. Use `occupied_slots()` to get every slot a session uses.
- Anything random takes a `seed`. Anything that searches takes a time or node limit.

## Commands

```bash
python -m pytest
python main.py info data/small
python main.py --help
python main.py solve data/small
streamlit run app.py
python -m src.evaluate      # several minutes, rewrites results/
```
