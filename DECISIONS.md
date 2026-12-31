# Technical decisions

| # | Decision | Why | Alternative | Trade-off |
|---|---|---|---|---|
| 1 | Write our own CSP solver and A* repair | They are the core AI of the project and we must explain them | Use only OR-Tools | Ours will probably be slower on large data |
| 2 | Keep the checker separate from the solver | A solver bug cannot hide itself | Trust the solver's output | The rules are written in two places |
| 3 | Store only the start slot of a lab | A lab cannot be split between rooms or days by mistake | Store two placements for each lab | Code must use `occupied_slots()` |
| 4 | Labs start only in slots 1, 3 or 5 | Fewer choices, so a smaller search | Any two slots in a row | Some possible timetables are never considered |
| 5 | Use CSV files | Easy to read, edit and show in the viva | A database | No protection if two people edit at once |
| 6 | Use synthetic data with a fixed seed | Private, repeatable, and lets us control the difficulty | Real university data | Results may differ on real timetables |
| 7 | Compare UCS, h1 and h2 for repair | Shows what a heuristic is worth, using the heuristic design taught in class | Use only one heuristic | More tests and experiments to run |
| 8 | Every move costs at least 1 | A zero-cost step could let UCS run forever | Free moves for small changes | Very small changes still count as a cost |
| 9 | Repair always places the first displaced session by name | Every displaced session must be placed at some point, so other orders only repeat the same timetables | Try every order | The search is smaller, but the reason needs explaining |
| 10 | Improve the chosen timetable by hill climbing | CSP timetables are valid but score only about 66-68 | Return the first valid timetable | Can stop at a local best, and takes longer |
| 11 | Restart the solver after a node limit | Some random orders get stuck for a long time | One long search | Did not solve more cases in our evaluation, but helped in some trial runs |
| 12 | Count places before searching | Backtracking would try a huge number of cases to see that 30 classes do not fit in 29 places | Let the search find out | Only catches simple shortages |
| 13 | If A* reaches 200,000 nodes, make a new timetable | The user always gets an answer | Search until memory runs out | Many more classes move, and we tell the user so |
| 14 | Streamlit for the app | Whole app in one Python file | React with an API | Reruns the script on every click, so results are kept in session state |
| 15 | Keep the look of the app in `src/ui.py` | `app.py` stays about the flow, and AI code stays separate | Put all HTML in `app.py` | One more file to read |
