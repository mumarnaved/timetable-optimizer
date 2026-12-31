# Evaluation

Every number comes from `python -m src.evaluate`. Raw data is in `results/*.csv` and all averages are in `results/summary.md`. Times were measured on one CPU core of a cloud computer, so they will differ on another machine.

## 1. Making a timetable

10 random universities for each size, 10-second search limit.

| Size | Greedy: complete | Our agent: complete | OR-Tools: complete | Greedy utility | Our agent utility | OR-Tools utility |
|---|---|---|---|---|---|---|
| Small | 10/10 | 10/10 | 10/10 | 60.2 | 95.5 | 67.8 |
| Medium | 10/10 | 10/10 | 10/10 | 61.7 | 94.2 | 66.7 |
| Large | 7/10 | 10/10 | 10/10 | 61.8 | 92.5 | 66.2 |
| Tight | 0/10 | 9/10 | 10/10 | - | 74.0 | 67.0 |

![Utility](../results/utility.png)

- No method produced a clash. Greedy fails by leaving classes out.
- Our solver alone scores 65.7 to 68.0. Most of the gain comes from choosing between candidates and hill climbing.
- The OR-Tools model only looks for a valid timetable. It was not asked to maximize utility, so its utility is not a fair test of OR-Tools.
- Utility averages use complete timetables only, so greedy's large average covers 7 cases and our tight average covers 9.
- Our agent is slower than greedy: 9.3 seconds on average for large, against 0.04.

## 2. Which solver feature matters?

10 random tight universities, 10-second limit.

| Solver | Solved |
|---|---|
| Plain backtracking | 1/10 |
| + MRV | 8/10 |
| + LCV | 8/10 |
| + forward checking | 8/10 |
| + restarts (full solver) | 8/10 |

![Solver features](../results/solver_features.png)

- MRV made the difference. The later features did not solve more cases.
- All versions with MRV failed on the same two universities (seeds 3 and 7). OR-Tools solved both, so they do have a solution.
- Node counts are in the raw data. They include runs that were stopped by the time limit, so a faster version can show more nodes.

## 3. Repairing a timetable

30 disruptions: a room or teacher unavailable for one day, 10 each on small, medium and tight. Limit: 100,000 generated nodes.

| Method | Finished | Classes moved | Cost | Nodes generated |
|---|---|---|---|---|
| UCS (h = 0) | 13/30 | 1.2 | 2.5 | 6,446 |
| A* with h1 | 23/30 | 1.2 | 2.5 | 673 |
| A* with h2 | 24/30 | 1.2 | 2.5 | 80 |
| Solve again from the start | 28/30 | 62.2 | - | - |

The last three columns are means over the 13 cases that every method finished. These are the easier cases.

![Repair nodes](../results/repair_nodes.png)

- All three searches found the same cost, as expected from admissible heuristics.
- h2 generated about 81 times fewer nodes than UCS and about 8 times fewer than h1.
- Repair moved 1.2 classes on average. Solving again moved 62.2.
- A* with h2 reached the limit in 6 of 10 tight cases. The program allows 200,000 nodes and then makes a new timetable.

**Effective branching factor (b\*):** mean 369 for UCS, 69 for h1 and 61 for h2. These are far higher than the textbook 8-puzzle values because each class has many possible places and most repairs are only 1 or 2 moves deep. With depth 1, b* is simply the number of nodes generated. For this problem, nodes generated is the clearer measure.

## 4. Changing the weights

We chose the best of 10 valid medium timetables with four sets of weights. Default, "teachers first" and "students first" all chose timetable 3. "Course spread first" chose timetable 5: course spread rose from 0.789 to 0.811, while the gaps score fell from 0.888 to 0.824. So the weights can change the decision, but timetable 3 was a strong choice for most of them.

## Limitations

- Data is synthetic, so real university data may be harder or easier.
- Our solver can time out on very tight data that OR-Tools solves.
- Hill climbing can stop at a local best.
- The repair allows each class to move only once, and the move costs are our own choice.
- Only 10 cases per size were tested.
