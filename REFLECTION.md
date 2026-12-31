# Reflection

_The team answers these in its own words, 2-4 sentences each._

## What was the hardest part?

Very tight timetables were the hardest for the solver: in our evaluation it solved 8 of 10 tight universities in 10 seconds and got stuck on the other two. Working as three people on one laptop was also hard, because each of us needed a separate folder and GitHub login.

## What did we not understand at first, and how did we learn it?

CSP was not in the lecture slides we had, so we learned it through our own code. MRV places the class with the fewest options first, and forward checking removes options that now clash. Our results showed why MRV matters: solved tight cases went from 1 to 8 out of 10.

## Where was the AI wrong or unhelpful, and how did we notice?

The AI's loader accepted a class with an empty course name, so we added a check and a test for it. Its first commit had `loader.py` without `models.py`, so the loader could not run until the next commit. Its `pip install` command also failed on our laptop, and we had to use `py -m pip`.

## What are the limits of our system?

_See the limitations in `docs/EVALUATION.md`. Say which one matters most and why._

The most important limit is very tight data: OR-Tools solved all 10 tight cases, but our solver solved 8. A* repair with h2 also reached its node limit in 6 of 10 tight cases. All our data is synthetic, so we have not tested a real UMT timetable.

## What would we improve with more time?

We would test real UMT rooms, teachers and class timings. We would also improve the solver for tight data, and let hill climbing swap two classes instead of moving only one at a time.
