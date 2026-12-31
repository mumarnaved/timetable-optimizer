"""Creates the synthetic datasets. Run: python -m src.generate_data"""
import csv
import random
from pathlib import Path

from src.models import ALL_SLOTS, BLOCKED_SLOTS

COURSES = ("Artificial Intelligence", "Programming", "Databases", "Statistics", "English")
LAB_COURSES = COURSES[:2]
# name: (sections, teachers, lecture rooms, lab rooms, [most slots a teacher is away])
SIZES = {
    "small": (3, 5, 3, 1),
    "medium": (9, 14, 5, 2),
    "large": (18, 28, 8, 3),
    "tight": (4, 4, 2, 1, 13),   # teachers are away often, so few places are left
    "impossible": (3, 5, 1, 1),  # 30 lectures but one room has only 29 slots
}


def _write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def generate(folder, sections, teachers, lecture_rooms, lab_rooms, max_away=3, seed=42):
    rng = random.Random(seed)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    open_slots = [s for s in ALL_SLOTS if s not in BLOCKED_SLOTS]

    rooms = [(f"R{i + 1:02}", "lecture", (60, 50)[i % 2]) for i in range(lecture_rooms)]
    rooms += [(f"L{i + 1:02}", "lab", 50) for i in range(lab_rooms)]
    _write(folder / "rooms.csv", ("room_id", "type", "capacity"), rooms)

    teacher_rows = []
    for i in range(teachers):
        away = set(rng.sample(open_slots, rng.randint(max(0, max_away - 3), max_away)))
        likes_morning = rng.random() < 0.5
        liked = [s for s in open_slots if s not in away and (int(s[3]) <= 3) == likes_morning]
        teacher_rows.append((f"T{i + 1:02}", f"Teacher {i + 1:02}",
                             ";".join(s for s in open_slots if s in away), ";".join(liked)))
    _write(folder / "teachers.csv",
           ("teacher_id", "name", "unavailable_slots", "preferred_slots"), teacher_rows)

    section_ids = [f"S{i + 1:02}" for i in range(sections)]
    _write(folder / "sections.csv", ("section_id", "student_count"),
           [(s, rng.randint(30, 50)) for s in section_ids])

    load = {row[0]: 0 for row in teacher_rows}
    classes = []
    for section in section_ids:
        for course in COURSES:
            teacher = min(load, key=lambda t: (load[t], rng.random()))
            classes.append((f"C{len(classes) + 1:03}", course, section, teacher, "lecture", 2))
            load[teacher] += 2
            if course in LAB_COURSES:
                classes.append((f"C{len(classes) + 1:03}", course, section, teacher, "lab", 1))
                load[teacher] += 2
    _write(folder / "classes.csv",
           ("class_id", "course", "section_id", "teacher_id", "type", "sessions_per_week"), classes)


if __name__ == "__main__":
    for name, size in SIZES.items():
        generate(Path("data") / name, *size)
        print(f"data/{name} created")
