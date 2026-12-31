"""Tests a finished timetable against hard rules H1-H8.

It never uses the solver, so a solver bug cannot hide itself.
"""
from collections import defaultdict
from dataclasses import dataclass

from src.models import ALL_SLOTS, BLOCKED_SLOTS, LAB_START_NUMBERS, occupied_slots


@dataclass(frozen=True)
class Violation:
    rule: str
    message: str


def check_timetable(dataset, timetable):
    """Returns every broken rule. An empty list means the timetable is valid."""
    found = []
    used = {"H1": defaultdict(list), "H2": defaultdict(list), "H3": defaultdict(list)}

    for session_id in dataset.sessions:
        if session_id not in timetable:
            found.append(Violation("MISSING", f"{session_id} has no place"))

    for session_id, place in timetable.items():
        session = dataset.sessions.get(session_id)
        room = dataset.rooms.get(place.room_id)
        if session is None or room is None or place.start_slot not in ALL_SLOTS:
            found.append(Violation(
                "UNKNOWN", f"{session_id} in {place.room_id} at {place.start_slot}: "
                           "unknown session, room or slot"))
            continue

        students = dataset.sections[session.section_id].student_count
        if students > room.capacity:
            found.append(Violation(
                "H4", f"{session_id}: {students} students in {room.room_id} "
                      f"(capacity {room.capacity})"))
        if session.type != room.type:
            found.append(Violation(
                "H5", f"{session_id}: {session.type} placed in {room.type} room {room.room_id}"))
        if session.type == "lab" and int(place.start_slot[3:]) not in LAB_START_NUMBERS:
            found.append(Violation(
                "H8", f"{session_id}: lab cannot start at {place.start_slot}"))

        teacher = dataset.teachers[session.teacher_id]
        for slot in occupied_slots(session.type, place.start_slot):
            if slot in teacher.unavailable:
                found.append(Violation(
                    "H6", f"{session_id}: {teacher.teacher_id} is unavailable at {slot}"))
            if slot in room.unavailable:
                found.append(Violation(
                    "H6", f"{session_id}: {room.room_id} is unavailable at {slot}"))
            if slot in BLOCKED_SLOTS:
                found.append(Violation("H7", f"{session_id}: {slot} is blocked"))
            used["H1"][room.room_id, slot].append(session_id)
            used["H2"][session.teacher_id, slot].append(session_id)
            used["H3"][session.section_id, slot].append(session_id)

    for rule, table in used.items():
        for (who, slot), ids in table.items():
            if len(ids) > 1:
                found.append(Violation(rule, f"{who} is double-booked at {slot}: {', '.join(ids)}"))
    return found
