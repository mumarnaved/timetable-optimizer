# System flow

## Architecture

```mermaid
flowchart TD
    CSV[CSV files] --> L[loader.py: read and validate]
    L -->|bad data| E[Error with file and row]
    L --> A[agent.py]
    A --> D[domains.py: allowed places, H4-H8]
    D --> S[csp_solver.py: several valid timetables]
    S -->|no solution| N[Reason shown to the user]
    S --> U[utility.py: choose best, hill climbing]
    U --> C{checker.py: H1-H8}
    C -->|valid| O[app.py, main.py, exports.py]
    O -->|room or teacher unavailable| R[repair.py: A* search]
    R -->|repaired| C
    R -->|too hard| S
```

`app.py` and `main.py` are two ways to use the same agent.

## Making a timetable

1. `loader.py` reads four CSV files. A mistake stops the program with the file and row.
2. `domains.py` lists every allowed room and slot for each session.
3. `csp_solver.py` first counts places. If there are too few, it explains why and stops.
4. It then searches: pick the session with the fewest places (MRV), try the least blocking place first (LCV), remove clashing options (forward checking), and go back if stuck.
5. This is repeated with different seeds, normally 5 times.
6. `utility.py` scores each timetable, picks the best and improves it.
7. `checker.py` tests the result. The agent refuses a timetable that breaks a rule.

## Repairing a timetable

1. The user says which room or teacher is unavailable, and when.
2. `repair.py` finds the displaced sessions.
3. A* places them one by one, always expanding the lowest f(n) = g(n) + h(n).
4. If a session needs an occupied place, the session in the way becomes displaced too.
5. When nobody is displaced, the repair is complete and is checked again.
6. If the node limit is reached, the agent makes a new timetable and says so.

## Course topics

| Topic | File | Evidence that it works |
|---|---|---|
| Constraint satisfaction | `src/csp_solver.py` | `tests/test_solver.py`, evaluation parts 1 and 2 |
| Informed search (A*) | `src/repair.py` | `tests/test_repair.py`, evaluation part 3 |
| Rational decisions (utility) | `src/utility.py` | `tests/test_utility.py`, evaluation part 4 |
| Agents and PEAS | `src/agent.py` | `tests/test_system.py` |

## PEAS in the code

| Part | Where |
|---|---|
| Performance | `utility`, `checker.py`, repair cost |
| Environment | `Dataset` in `models.py` |
| Actuators | `make_timetable`, `handle_disruption`, `exports.py` |
| Sensors | `loader.py`, `Disruption` |
