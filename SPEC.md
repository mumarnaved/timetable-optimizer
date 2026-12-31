# University Timetable Optimizer: Project Specification

**Course:** Introduction to Artificial Intelligence, Complex Computing Problem (CCP)
**Project option:** B01, Automated university timetable optimizer
**Instructor:** Maryam Afzal
**Team:** Muhammad Umar (F2024376134), Azaan Khan (F2024376114), Nadir Mehmood (F2024376141)
**Status:** Built. Numbers marked "target" are goals. Measured results are in `docs/EVALUATION.md`.

## 1. Problem

A university must place every class in a room and a time slot. No teacher, section or room can be used twice at the same time. Doing this by hand is slow, and one change, such as a closed room, can break many classes.

Our system will:

1. Generate a timetable with no clashes.
2. Prefer timetables that suit teachers and students.
3. Repair the timetable when a room or teacher becomes unavailable, while moving as few classes as possible.

## 2. Input and output

### Input (CSV files)

| File | Columns |
|---|---|
| `rooms.csv` | room_id, type (lecture/lab), capacity |
| `teachers.csv` | teacher_id, name, unavailable_slots, preferred_slots |
| `sections.csv` | section_id, student_count |
| `classes.csv` | class_id, course, section_id, teacher_id, type (lecture/lab), sessions_per_week |

All data is synthetic. No real teacher or student data is used.

### Time grid (assumption)

Monday to Friday, six slots a day of 75 minutes each:

| Slot | Time |
|---|---|
| 1 | 08:00-09:15 |
| 2 | 09:30-10:45 |
| 3 | 11:00-12:15 |
| 4 | 12:30-13:45 (blocked on Friday for Jumma) |
| 5 | 14:00-15:15 |
| 6 | 15:30-16:45 |

This gives 29 usable slots a week. A lecture takes one slot. A lab takes one of the pairs 1-2, 3-4 or 5-6.

### Output

- Timetable by section, teacher and room
- CSV export and calendar (`.ics`) export
- Utility score with a breakdown
- After a repair: a list of each moved class, its old place, its new place and the reason

## 3. Constraints

### Hard constraints (must never be broken)

| ID | Rule |
|---|---|
| H1 | A room holds at most one class at a time |
| H2 | A teacher teaches at most one class at a time |
| H3 | A section attends at most one class at a time |
| H4 | Room capacity is at least the section size |
| H5 | Labs go in lab rooms and lectures go in lecture rooms |
| H6 | No class is placed when its teacher or room is unavailable |
| H7 | No class is placed in a blocked slot |
| H8 | A lab uses two consecutive slots in the same room |

### Soft constraints (used in the utility score)

| ID | Preference | Weight |
|---|---|---|
| S1 | Teachers get their preferred slots | 0.4 |
| S2 | Sections have few empty gaps between classes | 0.3 |
| S3 | Sessions of the same course fall on different days | 0.2 |
| S4 | Room size is close to section size | 0.1 |

Each preference is scored from 0 to 1:

- **S1:** taught slots that the teacher prefers / all taught slots. Teachers with no preference are not counted.
- **S2:** taught slots / (taught slots + empty slots between classes), averaged over sections. The Jumma break is not a gap.
- **S3:** (different days used - 1) / (sessions - 1), averaged over the courses of each section, labs included.
- **S4:** students / room capacity, averaged over sessions.

`Utility = 100 x (0.4 S1 + 0.3 S2 + 0.2 S3 + 0.1 S4)`

The weights are our starting choice. We will change them during evaluation to show the trade-offs.

## 4. Course topics used

| Topic | How we use it | File |
|---|---|---|
| Constraint satisfaction (CSP) | Each session is a variable, each valid (slot, room) pair is a value, and H1-H8 are the constraints. Solved by backtracking with MRV, LCV and forward checking. | `src/csp_solver.py` |
| Informed search | A* finds the cheapest repair after a disruption. | `src/repair.py` |
| Rational decisions (utility) | The system generates several valid timetables and picks the one with the highest utility. | `src/utility.py` |
| Local search (supporting) | Hill climbing improves the utility of the chosen timetable. | `src/utility.py` |
| Agents / PEAS (supporting) | The full system is a **utility-based agent**: valid timetables are its goal, and utility chooses between them. | `src/agent.py` |

The class slides we have cover agents, search and utility, but not CSP. The CCP brief lists CSP as a course topic and maps it to B01. See `docs/CLASS_LINKS.md`.

### PEAS

| Part | Description |
|---|---|
| Performance | Zero hard violations, high utility, few moved classes, short solve time |
| Environment | Rooms, teachers, sections, classes, time slots and disruptions |
| Actuators | Assign a class, move a class, export a timetable, report that no solution exists |
| Sensors | CSV files, user settings and disruption events |

**Environment type:** fully observable, deterministic, sequential, discrete and single-agent. It is static while the agent is searching; a disruption starts a new problem.

## 5. Main algorithms

### 5.1 Timetable generation (CSP)

1. Build the domain of each session. H4-H8 remove invalid values at this stage.
2. Pick the session with the fewest remaining values (MRV).
3. Try values that remove the fewest options from other sessions first (LCV).
4. After each assignment, remove clashing values from related sessions (forward checking).
5. If any domain becomes empty, backtrack.
6. If the search is stuck, restart in a new random order with double the node limit.
7. Repeat with different seeds to get several valid timetables, then choose by utility.
8. Improve the chosen timetable by hill climbing: move one session to a free place whenever utility goes up.

### 5.2 Repair (A* search)

- **State:** the current timetable plus the set of displaced sessions that still need a place.
- **Start:** every session using the unavailable room or teacher slot is displaced.
- **Action:** place one displaced session. If the new place is occupied, the clashing sessions become displaced. A session that has already been moved cannot be displaced again, so the search always ends.
- **Goal:** no displaced sessions remain.
- **Cost of a move, g(n):** room change only = 1, new slot on the same day = 2, new day = 3.
- **Order of search:** f(n) = g(n) + h(n), with an explored set so the same state is not expanded twice.

We designed two heuristics by relaxing the problem, as taught in class:

| Heuristic | Constraint dropped | Value |
|---|---|---|
| h1 | All rules about where a session may go | Number of displaced sessions |
| h2 | Only "the new place must be free" | Sum of the cheapest allowed move of each displaced session |

With h = 0, A* becomes uniform-cost search (UCS). We use that as the uninformed comparison.

**Admissible:** every displaced session must be placed once. Each placement costs at least 1 (h1) and at least that session's cheapest allowed move (h2). Moving other sessions out of the way only adds cost, so neither heuristic overestimates.

**Consistent:** placing a session with step cost c removes at most c from h, and newly displaced sessions can only increase h. So h(n) <= c + h(n').

**Dominance:** h2 >= h1 for every state, so A* with h2 should not expand more nodes than with h1, apart from ties. Example: if a teacher is away and two of their classes are displaced, neither can keep its slot, so each move costs at least 2. Then h1 = 2 and h2 = 4.

### 5.3 When no timetable exists

The system must report one of two different results:

- **Infeasible:** no solution exists, with the reason where a simple check finds it, such as more classes than a teacher has free slots.
- **Timed out:** no solution was found within the time limit. This does not prove that none exists.

## 6. Tools explored beyond class

| Tool | Use | Limitation to investigate |
|---|---|---|
| Google OR-Tools (CP-SAT) | Solves the same problem, so we can compare it with our own solver | Harder to explain how it reached an answer |
| icalendar | Exports timetables to Google Calendar or Outlook | Repeating events and time zones need care |
| Streamlit | Simple interface for the demo | Reruns the whole script on each interaction |

OR-Tools is a comparison only. Our own CSP solver is the core of the project.

## 7. System flow

```text
CSV files -> Loader and validator -> CSP solver -> Candidate timetables
                                                          |
                                                          v
        Exports and UI <- Independent checker <- Utility selection
              |                   ^
              v                   |
       Disruption event ->  A* repair
```

The checker is separate from the solver. It tests every final timetable against H1-H8, so a bug in the solver cannot hide itself.

## 8. Evaluation plan

### Test datasets

| Dataset | Sections | Lecture sessions | Lab sessions | Teachers | Lecture rooms | Lab rooms |
|---|---|---|---|---|---|---|
| Small | 3 | 30 | 6 | 5 | 3 | 1 |
| Medium | 9 | 90 | 18 | 14 | 5 | 2 |
| Large | 18 | 180 | 36 | 28 | 8 | 3 |
| Tight | 4 | 40 | 8 | 4 (each away 10-13 slots) | 2 | 1 |
| Impossible | 3 | More than the rooms can hold | 6 | 5 | 1 | 1 |

### Comparisons

| Experiment | Compared with | Metrics |
|---|---|---|
| Generation | Greedy first-fit baseline, OR-Tools | Unplaced sessions, hard violations, utility, solve time |
| Solver features | Plain backtracking, then + MRV, + LCV, + forward checking | Nodes explored, backtracks, solve time |
| Repair | Solving again from scratch | Sessions moved, repair cost, utility, time |
| Heuristics | UCS (h = 0), then A* with h1 and h2 | Repair cost (must be equal), nodes generated and expanded, effective branching factor b*, time |

Each randomized experiment runs with at least 10 seeds. We report the mean and the worst case.

## 9. Acceptance tests

| ID | Test | Expected result |
|---|---|---|
| T1 | Solve the small dataset | All sessions placed, zero violations, under 5 seconds (target) |
| T2 | Solve the medium dataset | All sessions placed, zero violations, under 60 seconds (target) |
| T3 | Close one room on the small dataset | Valid repair, or a clear message that no repair was found |
| T4 | Make one teacher unavailable for a day | None of that teacher's sessions remain on that day |
| T5 | Repair compared with a full re-solve | Repair moves fewer sessions (target) |
| T6 | Solve the impossible dataset | Reports "infeasible" and does not crash or hang |
| T7 | Load a CSV with a missing teacher | Clear error naming the file and row |
| T8 | Give the checker a timetable with a planted clash | The checker finds the clash |
| T9 | Run twice with the same seed | Same timetable both times |

The tests in `tests/` cover T1-T4 and T6-T9. T5 is measured in `docs/EVALUATION.md`.

## 10. Work split

| Member | Module | Also responsible for |
|---|---|---|
| Member 1 | Data loader, CSP solver, checker | Solver tests, solver section of `DECISIONS.md` |
| Member 2 | A* repair, utility scoring | Repair tests, `FLOW.md` |
| Member 3 | Baselines, evaluation, agent, Streamlit app, exports | Results tables, `README.md` |

Each member commits their own work from their own GitHub account and reviews another member's module. All three must be able to explain the full system in the viva.

### Required repository documents

| File | Content | Written by |
|---|---|---|
| `README.md` | Overview, features, setup and how to run | Member 3 |
| `AGENTS.md` | Project context, structure and rules for AI coding tools | Member 1 |
| `DECISIONS.md` | Technical decisions, alternatives and trade-offs | All, for their own module |
| `FLOW.md` | How data moves through the system | Member 2 |
| `AI_USAGE.md` | AI tools, real prompts, corrections and checks | All, updated during the work |
| `CONTRIBUTING.md` | What each member did | All |
| `REFLECTION.md` | Challenges, limitations and lessons | All |
| `requirements.txt` | Dependencies | Member 1 |

The project uses no API keys, so `.env.example` is not needed unless that changes. The repository also includes an architecture diagram, the course topic mapping, sample inputs and outputs, tests and measured results. The final submission is a ZIP file, the GitHub link and a 2-3 minute demo video.

The split above is the plan. `CONTRIBUTING.md` records what each member really did.

## 11. Milestones

1. Repository setup, sample data, loader and checker
2. CSP solver and greedy baseline
3. Utility scoring and candidate selection
4. A* repair
5. OR-Tools comparison and full evaluation
6. Streamlit app and exports
7. Documentation, demo video and viva practice

## 12. Out of scope

- Real university data or a connection to the LMS
- User accounts and online deployment
- Exam timetables
- Choosing which teacher teaches which course

## 13. Main risks

| Risk | Plan |
|---|---|
| Solver is slow on large data | Time limit, restarts, and an honest report of the limit |
| A* uses too much memory when many sessions are displaced | Node limit, then fall back to a full re-solve and tell the user |
| One member does not understand the code | Weekly walkthrough where each member explains another member's module |
