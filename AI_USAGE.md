# AI usage

We used Claude (Anthropic) to plan this project and to write its code, tests and first drafts of the documents. The team's own reviews, changes and tests are recorded in the last section.

The project was built first and then committed to GitHub in parts by the three members on 31 December.

## What the AI did

| Stage | Representative prompt | What it produced | How it was checked |
|---|---|---|---|
| Plan | "we should start from b01" | `SPEC.md` | Compared with the CCP brief |
| Data, loader, checker | "man get up we have to do this and start" | `models.py`, `loader.py`, `checker.py`, sample data | One test for each broken rule. OR-Tools confirmed the small, medium and large data can be solved. |
| Match with class | Uploaded our lecture slides | UCS comparison, heuristics h1 and h2, `docs/CLASS_LINKS.md` | Terms compared with the slides |
| Solver, utility, repair, app, evaluation | "we have to complete this today because 12:00 am is deadline tonight" | The remaining code, tests and results | Automated tests, checker, brute-force comparison, OR-Tools |
| New interface | "interface acha kare iska fully professional and with skeletoon loaders" | `src/ui.py`, new `app.py`, theme, fonts and tests | Automated tests, and clicking through the app in a browser |

## Problems found while building

| Problem | How it was found | Fix |
|---|---|---|
| Normal datasets were too easy to compare solver features | Every version solved them without backtracking | Added the tight dataset |
| Some random orders got stuck for the full time limit | Trial runs on tight data | Added restarts |
| The same seed could give different results in a new Python process | Code review: sets have no fixed order | Used ordered dictionaries, and added a test with two processes |
| Valid timetables had low utility (about 66) | Compared with the greedy score (about 61) | Added hill climbing |

## Strategies that worked

- A written specification with acceptance tests before the code
- A checker that is separate from the solver
- Small cases where the right answer can be worked out by hand or brute force

## What the team checked and changed

_Each member fills in at least one row. Write only what you really did._

| Member | What I reviewed or tested | What I found or changed |
|---|---|---|
| Muhammad Umar | Reviewed `loader.py` and `checker.py`. Ran `py -m pytest` myself: 72 tests passed. | The AI wrote the empty course check; I reviewed and tested it. I set up the repo and pushed the first files. `pip` was not working on my laptop, so I used `py -m pip`. |
| Azaan Khan | Reviewed `utility.py`. Ran `py -m pytest tests/test_utility.py` myself: 5 passed. | Added a test for the total utility score; the AI wrote the code, I reviewed it. My first push used the wrong GitHub login, so I signed in again with a code. |
| Nadir Mehmood | Reviewed `app.py`. Opened the app myself, made a timetable for the small dataset, and repaired it with room R02 closed on Wednesday: 5 classes moved. | Added our team names to the app. The AI wrote the line, I checked it in the app. The app needs `py -m streamlit run app.py` on this laptop. |
