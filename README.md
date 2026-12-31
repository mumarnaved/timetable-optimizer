# University Timetable Optimizer

Makes a clash-free university timetable, picks a good one, and repairs it when a room or teacher becomes unavailable. Semester project (CCP, option B01) for Introduction to Artificial Intelligence, UMT.

## The problem

Every class needs a room and a time. No teacher, section or room can be used twice at once. Doing this by hand is slow, and one closed room can break many classes.

## Features

- Makes a timetable that follows 8 hard rules, or explains why none is possible
- Scores timetables from 0 to 100 and improves them
- Repairs a timetable after a disruption with the cheapest set of moves it can find
- Checks every result with a separate checker
- Streamlit app, command line, CSV and calendar (`.ics`) export

## AI concepts

| Concept | Use |
|---|---|
| Constraint satisfaction | Backtracking with MRV, LCV and forward checking makes the timetable |
| Informed search | A* with two heuristics repairs it |
| Rational decisions | A utility function chooses between timetables |
| Agents / PEAS | A utility-based agent connects the parts |

## Results

- Mean utility 94.2 on medium universities, against 61.7 for the greedy baseline.
- On 10 very tight universities, greedy completed 0 timetables and our agent completed 9.
- A* repair moved 1.2 classes on average. Solving again moved 62.2 (13 comparable cases).

Details and limitations are in [docs/EVALUATION.md](docs/EVALUATION.md).

## Setup

Needs Python 3.10 or newer. Run these in the project folder:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows. On Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

## Run the app

```bash
streamlit run app.py
```

## Command line

```bash
python main.py new data/demo --size small --seed 7
python main.py solve data/demo --out output/timetable.csv
python main.py check data/demo output/timetable.csv
python main.py repair data/demo output/timetable.csv --teacher T01 --slots Mon
python main.py calendar data/demo output/timetable.csv S01
python main.py solve data/impossible
python -m src.evaluate
```

`python main.py --help` lists every command. The last line repeats all experiments and takes several minutes.

## Technology

Python, Streamlit, pandas, Google OR-Tools (comparison only), icalendar, matplotlib, pytest.

## Files

| Path | Purpose |
|---|---|
| `app.py`, `main.py` | App and command line |
| `src/` | Loader, checker, solver, utility, repair, agent, exports, evaluation, and the look of the app (`ui.py`) |
| `.streamlit/`, `static/` | App theme and fonts (Poppins and Sora, Open Font License) |
| `data/` | Small, medium, large, tight and impossible datasets |
| `examples/` | Sample timetables, including one with planted clashes |
| `results/` | Measured results and charts |
| `tests/` | Automated tests |
| [SPEC.md](SPEC.md) | Specification |
| [FLOW.md](FLOW.md) | Architecture and data flow |
| [DECISIONS.md](DECISIONS.md) | Technical decisions and trade-offs |
| [AI_USAGE.md](AI_USAGE.md) | How we used AI |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Who did what |
| [REFLECTION.md](REFLECTION.md) | Challenges and lessons |
| [docs/CLASS_LINKS.md](docs/CLASS_LINKS.md) | Links to our lectures and viva questions |

All data is synthetic. The time slots are an assumption and are set in `src/models.py`.
