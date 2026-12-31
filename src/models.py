"""Data types and the weekly time grid shared by every module."""
from dataclasses import dataclass

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")
SLOT_TIMES = {
    1: "08:00-09:15",
    2: "09:30-10:45",
    3: "11:00-12:15",
    4: "12:30-13:45",
    5: "14:00-15:15",
    6: "15:30-16:45",
}
ALL_SLOTS = tuple(f"{day}{number}" for day in DAYS for number in SLOT_TIMES)
BLOCKED_SLOTS = frozenset({"Fri4"})  # Jumma
LAB_START_NUMBERS = (1, 3, 5)  # labs use slot pairs 1-2, 3-4 or 5-6


@dataclass(frozen=True)
class Room:
    room_id: str
    type: str
    capacity: int
    unavailable: frozenset = frozenset()


@dataclass(frozen=True)
class Teacher:
    teacher_id: str
    name: str
    unavailable: frozenset
    preferred: frozenset


@dataclass(frozen=True)
class Section:
    section_id: str
    student_count: int


@dataclass(frozen=True)
class Session:
    """One weekly meeting of a class. This is what gets a room and a slot."""
    session_id: str
    class_id: str
    course: str
    section_id: str
    teacher_id: str
    type: str


@dataclass(frozen=True, order=True)
class Placement:
    room_id: str
    start_slot: str


@dataclass(frozen=True)
class Dataset:
    rooms: dict
    teachers: dict
    sections: dict
    sessions: dict


def occupied_slots(session_type, start_slot):
    """Slots used by a session. A lab also uses the next slot of the same day."""
    if session_type == "lecture":
        return (start_slot,)
    day, number = start_slot[:3], int(start_slot[3:])
    return (start_slot, f"{day}{number + 1}")
