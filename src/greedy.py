"""Baseline: put each session in the first free place and never go back."""
from src.domains import build_domains, uses


def greedy_timetable(dataset):
    """Returns (timetable, sessions that could not be placed)."""
    timetable, unplaced, taken = {}, [], set()
    for sid, places in build_domains(dataset).items():
        session = dataset.sessions[sid]
        for place in places:
            wanted = uses(session, place)
            if taken.isdisjoint(wanted):
                timetable[sid] = place
                taken.update(wanted)
                break
        else:
            unplaced.append(sid)
    return timetable, unplaced
