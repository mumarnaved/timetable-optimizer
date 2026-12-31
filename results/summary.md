# Measured results

Created by `python -m src.evaluate`. Do not edit by hand.

## Generation

| Size | Method | Complete timetables | Classes left out (total) | Clashes | Mean utility | Mean seconds | Worst seconds |
|---|---|---|---|---|---|---|---|
| small | Greedy | 10/10 | 0 | 0 | 60.2 | 0.00 | 0.00 |
| small | Our CSP solver | 10/10 | - | 0 | 65.7 | 0.03 | 0.07 |
| small | Our full agent | 10/10 | - | 0 | 95.5 | 0.29 | 0.43 |
| small | OR-Tools | 10/10 | - | 0 | 67.8 | 0.18 | 0.27 |
| medium | Greedy | 10/10 | 0 | 0 | 61.7 | 0.01 | 0.01 |
| medium | Our CSP solver | 10/10 | - | 0 | 68.0 | 0.18 | 0.22 |
| medium | Our full agent | 10/10 | - | 0 | 94.2 | 2.25 | 2.71 |
| medium | OR-Tools | 10/10 | - | 0 | 66.7 | 1.33 | 1.83 |
| large | Greedy | 7/10 | 3 | 0 | 61.8 | 0.04 | 0.09 |
| large | Our CSP solver | 10/10 | - | 0 | 66.8 | 0.90 | 1.13 |
| large | Our full agent | 10/10 | - | 0 | 92.5 | 9.31 | 11.76 |
| large | OR-Tools | 10/10 | - | 0 | 66.2 | 5.04 | 6.07 |
| tight | Greedy | 0/10 | 25 | 0 | - | 0.00 | 0.00 |
| tight | Our CSP solver | 8/10 | - | 0 | 67.0 | 2.01 | 10.00 |
| tight | Our full agent | 9/10 | - | 0 | 74.0 | 2.06 | 10.11 |
| tight | OR-Tools | 10/10 | - | 0 | 67.0 | 0.07 | 0.08 |

## Solver features

| Solver | Solved | Mean nodes | Worst nodes | Mean seconds |
|---|---|---|---|---|
| Plain backtracking | 1/10 | 1690617 | 2163886 | 9.00 |
| + MRV | 8/10 | 50612 | 280377 | 2.01 |
| + LCV | 8/10 | 41952 | 273768 | 2.02 |
| + forward checking | 8/10 | 108365 | 607731 | 2.01 |
| + restarts (full solver) | 8/10 | 85535 | 428032 | 2.01 |

## Repair

Means use the 13 of 30 cases that every method finished.

| Method | Finished | Mean classes moved | Mean cost | Mean nodes generated | Mean b* | Mean utility | Mean seconds |
|---|---|---|---|---|---|---|---|
| UCS (h = 0) | 13/30 | 1.2 | 2.5 | 6446 | 369.09 | 93.4 | 0.043 |
| A* h1 | 23/30 | 1.2 | 2.5 | 673 | 69.33 | 93.4 | 0.016 |
| A* h2 | 24/30 | 1.2 | 2.5 | 80 | 61.38 | 93.4 | 0.014 |
| Solve again | 28/30 | 62.2 | - | - | - | 65.6 | 0.090 |

## Weights

| Weights | Chosen timetable | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|
| Default | 3 | 0.532 | 0.888 | 0.789 | 0.781 |
| Teachers first | 3 | 0.532 | 0.888 | 0.789 | 0.781 |
| Students first | 3 | 0.532 | 0.888 | 0.789 | 0.781 |
| Course spread first | 5 | 0.516 | 0.824 | 0.811 | 0.784 |
