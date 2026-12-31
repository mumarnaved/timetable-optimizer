"""The allowed places of every session, and what each place uses up."""
from src.models import ALL_SLOTS, BLOCKED_SLOTS, LAB_START_NUMBERS, Placement, occupied_slots


def build_domains(dataset):
    """Lists the places of each session that respect rules H4-H8."""
    domains = {}
    for session in dataset.sessions.values():
        students = dataset.sections[session.section_id].student_count
        teacher = dataset.teachers[session.teacher_id]
        places = []
        for start in ALL_SLOTS:
            if session.type == "lab" and int(start[3:]) not in LAB_START_NUMBERS:
                continue
            slots = set(occupied_slots(session.type, start))
            if slots & BLOCKED_SLOTS or slots & teacher.unavailable:
                continue
            for room in dataset.rooms.values():
                if (room.type == session.type and room.capacity >= students
                        and not slots & room.unavailable):
                    places.append(Placement(room.room_id, start))
        domains[session.session_id] = places
    return domains


def uses(session, place):
    """Everything a session occupies. Two sessions clash if these overlap (H1-H3)."""
    used = []
    for slot in occupied_slots(session.type, place.start_slot):
        used.append(("room", place.room_id, slot))
        used.append(("teacher", session.teacher_id, slot))
        used.append(("section", session.section_id, slot))
    return tuple(used)
