"""Scores a valid timetable from 0 to 100 and picks or improves the best one."""
from collections import defaultdict

from src.domains import build_domains, uses
from src.models import BLOCKED_SLOTS, DAYS, occupied_slots

WEIGHTS = {"S1": 0.4, "S2": 0.3, "S3": 0.2, "S4": 0.1}


def _average(values):
    values = list(values)
    return sum(values) / len(values) if values else 1.0


def soft_scores(dataset, timetable):
    """Each score is between 0 and 1."""
    liked = []                          # S1: is each taught slot one the teacher prefers?
    busy = defaultdict(set)             # S2: (section, day) -> slot numbers
    days = defaultdict(list)            # S3: (section, course) -> days
    fit = []                            # S4: how full is the room?
    for sid, place in timetable.items():
        s = dataset.sessions[sid]
        preferred = dataset.teachers[s.teacher_id].preferred
        for slot in occupied_slots(s.type, place.start_slot):
            if preferred:               # a teacher with no preferences is not counted
                liked.append(slot in preferred)
            busy[s.section_id, slot[:3]].add(int(slot[3:]))
        days[s.section_id, s.course].append(place.start_slot[:3])
        fit.append(dataset.sections[s.section_id].student_count
                   / dataset.rooms[place.room_id].capacity)

    taught, gaps = defaultdict(int), defaultdict(int)
    for (section, day), numbers in busy.items():
        taught[section] += len(numbers)
        gaps[section] += sum(n not in numbers and f"{day}{n}" not in BLOCKED_SLOTS
                             for n in range(min(numbers), max(numbers)))
    return {
        "S1": _average(liked),
        "S2": _average(taught[x] / (taught[x] + gaps[x]) for x in taught),
        "S3": _average((len(set(d)) - 1) / (min(len(d), len(DAYS)) - 1)
                       for d in days.values() if len(d) > 1),
        "S4": _average(fit),
    }


def utility(dataset, timetable, weights=WEIGHTS):
    """Weighted total out of 100. Weights are rescaled so they always add up to 1."""
    scores = soft_scores(dataset, timetable)
    return 100 * sum(weights[k] * scores[k] for k in scores) / sum(weights.values())


def choose_best(dataset, timetables, weights=WEIGHTS):
    """Rational decision: the timetable with the highest utility."""
    return max(timetables, key=lambda t: utility(dataset, t, weights))


def improve(dataset, timetable, weights=WEIGHTS, max_passes=3):
    """Hill climbing: move one session to a free place whenever utility goes up."""
    timetable = dict(timetable)
    domains = build_domains(dataset)
    taken = {u for sid, p in timetable.items() for u in uses(dataset.sessions[sid], p)}
    best = utility(dataset, timetable, weights)
    for _ in range(max_passes):
        improved = False
        for sid in list(timetable):
            session = dataset.sessions[sid]
            current = timetable[sid]
            taken.difference_update(uses(session, current))
            for place in domains[sid]:
                if place == current or not taken.isdisjoint(uses(session, place)):
                    continue
                timetable[sid] = place
                score = utility(dataset, timetable, weights)
                if score > best + 1e-9:
                    best, current, improved = score, place, True
            timetable[sid] = current
            taken.update(uses(session, current))
        if not improved:
            break
    return timetable
