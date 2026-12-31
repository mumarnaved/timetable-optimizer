"""The app's own HTML must be correct and safe."""
from dataclasses import replace

from streamlit.testing.v1 import AppTest

from src import ui
from src.loader import load_dataset, load_timetable


def test_week_table_marks_moved_classes_and_joins_lab_slots():
    data, timetable = load_dataset("data/small"), load_timetable("examples/small_valid.csv")
    moved = next(s.session_id for s in data.sessions.values() if s.section_id == "S01")
    html = ui.week_table(data, timetable, "S01", {moved})
    assert html.count('<div class="class') == 12        # 10 lectures and 2 labs
    assert html.count('rowspan="2"') == 2
    assert html.count("<br>Moved") == 1


def test_names_from_files_cannot_add_html():
    data, timetable = load_dataset("data/small"), load_timetable("examples/small_valid.csv")
    data.sessions["C001-1"] = replace(data.sessions["C001-1"], course="<script>x</script>")
    html = ui.week_table(data, timetable, "S01")
    assert "<script>" not in html and "&lt;script&gt;" in html


def test_undo_brings_back_the_old_timetable():
    app = AppTest.from_file("../app.py", default_timeout=60).run()
    press = lambda label: next(b for b in app.button if b.label == label).click().run()
    press("Generate timetable")
    before = dict(app.session_state.agent.timetable)
    next(s for s in app.selectbox if s.label == "Which one?").select("R02").run()
    press("Repair timetable")
    assert app.session_state.agent.timetable != before
    press("Undo last repair")
    assert not app.exception and app.session_state.agent.timetable == before
