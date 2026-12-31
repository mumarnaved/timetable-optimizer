"""The full workflow through the agent, the commands and the app."""
from datetime import date

import pytest
from icalendar import Calendar
from streamlit.testing.v1 import AppTest

from main import main
from src.agent import TimetableAgent
from src.checker import check_timetable
from src.exports import calendar_bytes, next_monday, save_csv
from src.loader import load_timetable
from src.repair import Disruption


def test_agent_solves_then_repairs_twice():
    agent = TimetableAgent.from_folder("data/small")
    assert agent.make_timetable(candidates=2).status == "solved"
    assert agent.handle_disruption(Disruption("room", "R01")).status == "repaired"
    assert agent.handle_disruption(
        Disruption("teacher", "T01", frozenset({"Mon1", "Mon2"}))).status == "repaired"
    assert check_timetable(agent.dataset, agent.timetable) == []   # both changes still hold


def test_agent_rebuilds_when_the_repair_is_too_hard():
    agent = TimetableAgent.from_folder("data/small")
    agent.make_timetable(candidates=1)
    plan = agent.handle_disruption(Disruption("room", "R02"), heuristic="zero", node_limit=50)
    assert plan.status == "rebuilt"
    assert check_timetable(agent.dataset, agent.timetable) == []


def test_agent_says_when_nothing_works():
    agent = TimetableAgent.from_folder("data/small")
    agent.make_timetable(candidates=1)
    before = agent.timetable
    assert agent.handle_disruption(Disruption("room", "L01")).status == "infeasible"
    assert agent.timetable == before


def test_csv_can_be_read_back(tmp_path):
    timetable = load_timetable("examples/small_valid.csv")
    save_csv(timetable, tmp_path / "t.csv")
    assert load_timetable(tmp_path / "t.csv") == timetable


def test_calendar_has_right_times():
    agent = TimetableAgent.from_folder("data/small")
    timetable = load_timetable("examples/small_valid.csv")
    events = Calendar.from_ical(
        calendar_bytes(agent.dataset, timetable, "S01", date(2027, 1, 4))).walk("VEVENT")
    assert len(events) == 12
    lab = next(e for e in events if "(lab)" in e["summary"])
    assert (lab.decoded("dtend") - lab.decoded("dtstart")).total_seconds() == 165 * 60
    assert lab.decoded("dtstart").utcoffset().total_seconds() == 5 * 3600


def test_next_monday():
    assert next_monday(date(2026, 12, 31)) == date(2027, 1, 4)
    assert next_monday(date(2027, 1, 4)) == date(2027, 1, 4)


def test_commands(tmp_path, capsys):
    data, out, fixed = str(tmp_path / "new"), str(tmp_path / "t.csv"), str(tmp_path / "r.csv")
    assert main(["new", data, "--seed", "7"]) == 0
    assert main(["solve", data, "--out", out]) == 0
    assert main(["check", data, out]) == 0
    assert main(["repair", data, out, "--teacher", "T01", "--slots", "Mon", "--out", fixed]) == 0
    assert main(["solve", "data/impossible"]) == 1
    assert main(["repair", data, out, "--room", "R99"]) == 2
    assert "unknown room 'R99'" in capsys.readouterr().err


@pytest.fixture
def app():
    return AppTest.from_file("../app.py", default_timeout=60).run()


def click(app, label):
    next(b for b in app.button if b.label == label).click()
    return app.run()


def test_app_generates_and_repairs(app):
    click(app, "Generate timetable")
    assert not app.exception and "Solved" in app.success[0].value
    click(app, "Repair timetable")
    assert not app.exception and "Repaired" in app.success[0].value


def test_app_explains_an_impossible_dataset(app):
    next(s for s in app.selectbox if s.label == "Dataset").select("impossible").run()
    click(app, "Generate timetable")
    assert not app.exception and "only 29 places" in app.error[0].value
