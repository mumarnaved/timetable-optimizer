"""Saves timetables as CSV and as a calendar file."""
import csv
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event

from src.models import DAYS, SLOT_TIMES, occupied_slots

ZONE = ZoneInfo("Asia/Karachi")


def save_csv(timetable, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("session_id", "room_id", "start_slot"))
        for sid, place in sorted(timetable.items()):
            writer.writerow((sid, place.room_id, place.start_slot))


def _clock(text):
    hour, minute = text.split(":")
    return time(int(hour), int(minute))


def calendar_bytes(dataset, timetable, owner, first_monday, weeks=16):
    """Weekly calendar of one section, teacher or room."""
    if first_monday.weekday() != 0:
        raise ValueError("first_monday must be a Monday")
    calendar = Calendar()
    calendar.add("prodid", "-//University Timetable Optimizer//EN")
    calendar.add("version", "2.0")
    for sid, place in sorted(timetable.items()):
        s = dataset.sessions[sid]
        if owner not in (s.section_id, s.teacher_id, place.room_id):
            continue
        slots = occupied_slots(s.type, place.start_slot)
        day = first_monday + timedelta(days=DAYS.index(place.start_slot[:3]))
        begin = _clock(SLOT_TIMES[int(slots[0][3:])].split("-")[0])
        end = _clock(SLOT_TIMES[int(slots[-1][3:])].split("-")[1])
        event = Event()
        event.add("uid", f"{sid}@timetable-optimizer")
        event.add("dtstamp", datetime.now(ZoneInfo("UTC")))
        event.add("summary", f"{s.course} ({s.type}) {s.section_id}")
        event.add("location", place.room_id)
        event.add("description", f"Teacher: {dataset.teachers[s.teacher_id].name}")
        event.add("dtstart", datetime.combine(day, begin, ZONE))
        event.add("dtend", datetime.combine(day, end, ZONE))
        event.add("rrule", {"freq": "weekly", "count": weeks})
        calendar.add_component(event)
    calendar.add_missing_timezones()
    return calendar.to_ical()


def next_monday(today=None):
    today = today or date.today()
    return today + timedelta(days=(7 - today.weekday()) % 7)
