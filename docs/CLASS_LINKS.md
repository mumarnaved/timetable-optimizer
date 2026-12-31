# How the project connects to our lectures

| Lecture | What was taught | Where we use it |
|---|---|---|
| Intro | Rational agents, maximizing utility | Choosing the best timetable |
| Lecture 2 | Agents, sensors, actuators, PEAS | PEAS table, `src/agent.py` |
| Lecture 3 | Agent types: reflex, model-based, goal-based, utility-based, learning | Our system is a utility-based agent |
| Lecture 4 | Knowledge-based agents, production rules | Not a main topic. The hard rules can be read as IF-THEN rules. |
| Uninformed search | BFS, DFS, DLS, IDS, UCS | Backtracking is a form of DFS. UCS is the comparison for A*. |
| Uniform cost search | Lowest path cost g(n), C*, step cost | Repair with h = 0 |
| Problem solving, part 2 | A*, f(n) = g(n) + h(n) | Repairing the timetable |
| Heuristic design | Relaxed problems, admissibility, consistency, dominance, b* | Designing and comparing h1 and h2 |

**Not in the slides we have:** constraint satisfaction (CSP), backtracking, MRV, LCV and forward checking. The CCP brief lists CSP as a course topic. If it is not taught before the viva, we must learn it ourselves.

**Outside class (also not in the slides):** Google OR-Tools, icalendar, Streamlit.

## Where to look in the code

| Question | File and function |
|---|---|
| How are H4-H8 applied? | `src/domains.py`, `build_domains` |
| How are clashes H1-H3 found? | `src/domains.py`, `uses`: two sessions clash if they use the same thing at the same time |
| MRV, LCV, forward checking, backtracking | `src/csp_solver.py`: `pick_session`, `order_places`, `prune`, `run` |
| Utility | `src/utility.py`, `soft_scores` and `utility` |
| f = g + h | `src/repair.py`, `_search` |
| h1 and h2 | `src/repair.py`, `RepairProblem.h` |
| Successor states | `src/repair.py`, `RepairProblem.successors` |

## Viva questions

**1. Which type of agent is your system?**
A utility-based agent. Its goal is a timetable with no clashes. Many timetables reach that goal, so it uses utility to pick the best one.

**2. Why is it not a simple reflex agent?**
A simple reflex agent only reacts with condition-action rules. Our system must search through many combinations before it acts.

**3. What are g(n), h(n) and f(n) in your repair?**
g(n) is the cost of the moves made so far. h(n) estimates the cost still needed for the displaced classes. f(n) is their sum, and A* expands the lowest f(n) first.

**4. Where did your heuristics come from?**
From relaxed problems. For h2 we ignore whether the new place is free, so each displaced class takes its cheapest allowed move. For h1 we ignore the placement rules too, so each class costs at least 1.

**5. Why are they admissible?**
Every displaced class must be placed once, and it cannot cost less than its cheapest move. So h never overestimates.

**6. What does consistent mean, and is yours consistent?**
h(n) <= c(n, a, n') + h(n'). Placing a class with cost c lowers h by at most c, so yes. This keeps A* optimal when we use an explored set.

**7. Why is h2 better than h1?**
h2 is never smaller than h1 and is still admissible, so h2 dominates h1. If a teacher is away and two classes are displaced, h1 = 2 but h2 = 4, because each class must change its slot.

**8. What happens if h = 0?**
A* becomes UCS. It finds the same lowest cost but usually expands more nodes.

**9. Can your search get stuck in an infinite loop?**
No. Every move costs at least 1, and a class that was already moved cannot be displaced again.

**10. How is backtracking related to DFS?**
Both go deep along one path first. Backtracking gives one class a place at a time and goes back as soon as a rule cannot be met.

**11. What is b\*?**
The effective branching factor. N + 1 = 1 + b* + (b*)^2 + ... + (b*)^d, where N is the number of nodes generated and d is the solution depth. Closer to 1 is better.

**12. Is the repair always the best possible one?**
It has the lowest cost under our rules, as long as the node limit is not reached. One rule is that each class can move only once. The move costs are our own choice.

**13. Why does your timetable score higher than the greedy one?**
Greedy takes the first free place and ignores preferences. We make several valid timetables, choose the best by utility, and improve it with hill climbing.

**14. Is your timetable the best possible one?**
Not guaranteed. Hill climbing stops when no single move helps, which can be a local best.

**15. Is OR-Tools better than your solver?**
On tight data, yes. It solved 10 of 10 tight cases in under 0.1 seconds, and our solver solved 8 of 10 in the 10-second limit. It is a professional solver. Ours is easier to explain, and was faster on small, medium and large data in our tests.

**16. Which solver feature helped most?**
MRV. It raised the solved tight cases from 1 to 8 out of 10. LCV, forward checking and restarts did not solve more cases in this test.

## Wording to be careful with

One A* slide says a complete algorithm finds all possible outcomes. The usual textbook meaning is that it always finds a solution if one exists, which is also how the uniform cost search slides use the word.
