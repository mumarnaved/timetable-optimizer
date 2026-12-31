"""Reads the CSV files and rejects bad data with the file name and row."""
import csv
from pathlib import Path

from src.models import ALL_SLOTS, Dataset, Placement, Room, Section, Session, Teacher

TYPES = ("lecture", "lab")


class DataError(ValueError):
    """The input files contain a mistake the user must fix."""


def _read_rows(path, columns):
    path = Path(path)
    if not path.is_file():
        raise DataError(f"{path.name}: file not found in {path.parent}")
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise DataError(f"{path.name}: missing column(s) {', '.join(missing)}")
        rows = []
        for row in reader:
            where = f"{path.name} row {reader.line_num}"
            rows.append((where, {c: (row[c] or "").strip() for c in columns}))
    if not rows:
        raise DataError(f"{path.name}: no data rows")
    return rows


def _new_id(where, value, column, existing):
    if not value:
        raise DataError(f"{where}: {column} is empty")
    if value in existing:
        raise DataError(f"{where}: duplicate {column} '{value}'")
    return value


def _positive_int(where, value, column):
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number < 1:
        raise DataError(f"{where}: {column} must be a whole number above 0, got '{value}'")
    return number


def _type(where, value):
    if value not in TYPES:
        raise DataError(f"{where}: type must be lecture or lab, got '{value}'")
    return value


def _slots(where, value, column):
    slots = frozenset(s.strip() for s in value.split(";") if s.strip())
    for slot in sorted(slots):
        if slot not in ALL_SLOTS:
            raise DataError(f"{where}: unknown slot '{slot}' in {column}")
    return slots


def _known(where, value, column, existing):
    if value not in existing:
        raise DataError(f"{where}: unknown {column} '{value}'")
    return value


def load_dataset(folder):
    folder = Path(folder)
    rooms, teachers, sections, classes, sessions = {}, {}, {}, set(), {}

    for where, r in _read_rows(folder / "rooms.csv", ("room_id", "type", "capacity")):
        key = _new_id(where, r["room_id"], "room_id", rooms)
        rooms[key] = Room(key, _type(where, r["type"]),
                          _positive_int(where, r["capacity"], "capacity"))

    columns = ("teacher_id", "name", "unavailable_slots", "preferred_slots")
    for where, r in _read_rows(folder / "teachers.csv", columns):
        key = _new_id(where, r["teacher_id"], "teacher_id", teachers)
        teachers[key] = Teacher(key, r["name"],
                                _slots(where, r["unavailable_slots"], "unavailable_slots"),
                                _slots(where, r["preferred_slots"], "preferred_slots"))

    for where, r in _read_rows(folder / "sections.csv", ("section_id", "student_count")):
        key = _new_id(where, r["section_id"], "section_id", sections)
        sections[key] = Section(key, _positive_int(where, r["student_count"], "student_count"))

    columns = ("class_id", "course", "section_id", "teacher_id", "type", "sessions_per_week")
    for where, r in _read_rows(folder / "classes.csv", columns):
        class_id = _new_id(where, r["class_id"], "class_id", classes)
        classes.add(class_id)
        section_id = _known(where, r["section_id"], "section_id", sections)
        teacher_id = _known(where, r["teacher_id"], "teacher_id", teachers)
        kind = _type(where, r["type"])
        if not r["course"]:
            raise DataError(f"{where}: course is empty")
        for n in range(1, _positive_int(where, r["sessions_per_week"], "sessions_per_week") + 1):
            session_id = f"{class_id}-{n}"
            sessions[session_id] = Session(session_id, class_id, r["course"],
                                           section_id, teacher_id, kind)

    return Dataset(rooms, teachers, sections, sessions)


def load_timetable(path):
    """Reads session_id, room_id, start_slot. The checker judges the content."""
    timetable = {}
    for where, r in _read_rows(path, ("session_id", "room_id", "start_slot")):
        key = _new_id(where, r["session_id"], "session_id", timetable)
        timetable[key] = Placement(r["room_id"], r["start_slot"])
    return timetable
