"""Demo app. Run: streamlit run app.py"""
import io
import random
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from src import ui
from src.agent import TimetableAgent
from src.exports import calendar_bytes, next_monday
from src.generate_data import SIZES, generate
from src.greedy import greedy_timetable
from src.loader import DataError, load_dataset
from src.models import ALL_SLOTS, DAYS
from src.repair import Disruption
from src.utility import WEIGHTS, soft_scores, utility

TEAM = "Muhammad Umar (F2024376134), Azaan Khan (F2024376114), Nadir Mehmood (F2024376141)"
FILES = ("rooms.csv", "teachers.csv", "sections.csv", "classes.csv")
SCORE_NAMES = {"S1": "Preferred times", "S2": "Few gaps", "S3": "Spread over days", "S4": "Room fit"}
GOOD = ("solved", "repaired", "rebuilt")

st.set_page_config(page_title="University Timetable Optimizer", page_icon=":material/calendar_month:",
                   layout="wide")
st.html(ui.CSS)
state = st.session_state


def use_dataset(dataset, name):
    for key in ("agent", "plan"):
        state.pop(key, None)
    state.dataset, state.name = dataset, name
    state.moved, state.history = [], []


def ask_for(job):
    """Button click: remember the job, so the page can show a skeleton while it runs."""
    state.job = job


def make_timetable(weights):
    agent = TimetableAgent(state.dataset, weights)
    state.plan = agent.make_timetable(time_limit=30)
    state.moved, state.history = [], []
    state.pop("agent", None)
    if state.plan.status == "solved":
        state.agent = agent
        st.toast("Timetable ready")


def repair_timetable():
    agent = state.agent
    before = (agent.dataset, agent.timetable, state.moved, state.plan)
    slots = frozenset(s for s in ALL_SLOTS if state.when == "All week" or s[:3] == state.when)
    state.plan = agent.handle_disruption(Disruption(state.kind, state.target, slots))
    if state.plan.status in GOOD:
        state.history.append(before)
        state.moved = state.plan.result.moves
        st.toast("Timetable updated")


def undo_repair():
    state.agent.dataset, state.agent.timetable, state.moved, state.plan = state.history.pop()


with st.sidebar:
    st.subheader("Data")
    source = st.radio("Source", ("Sample", "New random", "Upload"), horizontal=True)
    try:
        if source == "Sample":
            name = st.selectbox("Dataset", list(SIZES), filter_mode=None, format_func=str.capitalize)
            if state.get("name") != name:
                use_dataset(load_dataset(Path("data") / name), name)
        elif source == "New random":
            size = st.selectbox("Size", list(SIZES), filter_mode=None, format_func=str.capitalize)
            if st.button("Create dataset", width="stretch"):
                seed = random.randint(1, 9999)
                with tempfile.TemporaryDirectory() as folder:
                    generate(folder, *SIZES[size], seed=seed)
                    use_dataset(load_dataset(folder), f"random {size}, seed {seed}")
        else:
            uploads = st.file_uploader("The four CSV files", type="csv", accept_multiple_files=True,
                                       help=", ".join(FILES))
            if st.button("Load files", width="stretch"):
                with tempfile.TemporaryDirectory() as folder:
                    for item in uploads:
                        if item.name in FILES:
                            (Path(folder) / item.name).write_bytes(item.getvalue())
                    use_dataset(load_dataset(folder), "uploaded files")
    except DataError as error:
        st.error(f"Data error: {error}")

    st.subheader("What matters most?")
    st.caption("Used the next time you generate a timetable.")
    weights = {k: st.slider(SCORE_NAMES[k], 0, 100, int(WEIGHTS[k] * 100)) for k in WEIGHTS}
    if not any(weights.values()):
        st.warning("All weights are 0, so the default weights are used.")
        weights = WEIGHTS

if "dataset" not in state:
    with st.container(key="hero"):
        st.html(ui.hero(TEAM))
    st.html(ui.empty_state("No dataset yet", "Choose or create a dataset in the sidebar to begin."))
    st.stop()

size = state.dataset
with st.container(key="hero"):
    left, right = st.columns([4, 1.3], vertical_alignment="bottom")
    left.html(ui.hero(TEAM, f"Dataset {state.name}: {len(size.sections)} sections, "
                            f"{len(size.teachers)} teachers, {len(size.rooms)} rooms, "
                            f"{len(size.sessions)} sessions a week"))
    right.button("Generate timetable", type="primary", width="stretch",
                 on_click=ask_for, args=("generate",))

job = state.pop("job", None)
waiting = st.empty()      # always here, so the tabs below keep their place and stay open
if job:
    waiting.html(ui.skeleton("Searching for a clash-free timetable..." if job == "generate"
                             else "Searching for the cheapest repair..."))
    if job == "generate":
        make_timetable(weights)
    else:
        repair_timetable()
    waiting.empty()

if "plan" in state:
    show = st.success if state.plan.status in GOOD else st.error
    show(f"{state.plan.status.capitalize()}: {state.plan.message}")
if "agent" not in state:
    if "plan" not in state:
        st.html(ui.empty_state("Your timetable will appear here",
                               "Press Generate timetable to build one for this dataset."))
    st.stop()

agent = state.agent
baseline, unplaced = greedy_timetable(agent.dataset)
note = (f"Greedy baseline leaves {len(unplaced)} class(es) without a place" if unplaced
        else f"Greedy baseline scores {utility(agent.dataset, baseline, agent.weights):.1f}")
st.html(ui.score_cards(utility(agent.dataset, agent.timetable, agent.weights), note,
                       [(SCORE_NAMES[k], v)
                        for k, v in soft_scores(agent.dataset, agent.timetable).items()]))

week, fix = st.tabs(["Timetable", "Repair"])

with week:
    left, right = st.columns(2)
    view = left.segmented_control("View by", ("Section", "Teacher", "Room"), default="Section",
                                  required=True)
    owners = {"Section": agent.dataset.sections, "Teacher": agent.dataset.teachers,
              "Room": agent.dataset.rooms}[view]
    owner = right.selectbox(view, list(owners), filter_mode=None)
    if state.moved:
        changed = Counter(agent.dataset.sessions[m.session_id].section_id for m in state.moved)
        st.caption("Moved classes by section: "
                   + ", ".join(f"{section} ({n})" for section, n in sorted(changed.items())))
    st.html(ui.colour_key())
    st.html(ui.week_table(agent.dataset, agent.timetable, owner, {m.session_id for m in state.moved}))

    saved = io.StringIO()
    pd.DataFrame([(sid, p.room_id, p.start_slot) for sid, p in sorted(agent.timetable.items())],
                 columns=["session_id", "room_id", "start_slot"]).to_csv(saved, index=False)
    left, right = st.columns(2)
    left.download_button("Download full timetable (CSV)", saved.getvalue(), "timetable.csv", width="stretch")
    right.download_button(f"Download calendar for {owner} (.ics)",
                          calendar_bytes(agent.dataset, agent.timetable, owner, next_monday()),
                          f"{owner}.ics", "text/calendar", width="stretch")

with fix:
    st.write("Tell the system what is unavailable. A* search then moves as few classes as it can.")
    a, b, c = st.columns(3)
    kind = a.segmented_control("What is unavailable?", ("room", "teacher"), key="kind",
                               default="room", required=True, format_func=str.capitalize)
    b.selectbox("Which one?", list(agent.dataset.rooms if kind == "room" else agent.dataset.teachers),
                key="target", filter_mode=None)
    c.selectbox("When?", (*DAYS, "All week"), key="when", filter_mode=None,
                format_func=lambda day: ui.DAY_NAMES.get(day, day))
    left, right, _ = st.columns([1, 1, 2])
    left.button("Repair timetable", type="primary", width="stretch",
                on_click=ask_for, args=("repair",))
    right.button("Undo last repair", width="stretch",
                 disabled=not state.history, on_click=undo_repair)
    if state.moved:
        st.dataframe(pd.DataFrame([{
            "Course": agent.dataset.sessions[m.session_id].course,
            "Section": agent.dataset.sessions[m.session_id].section_id,
            "From": f"{m.old.room_id}, {m.old.start_slot}", "To": f"{m.new.room_id}, {m.new.start_slot}",
            "Cost": m.cost, "Reason": m.reason.capitalize()} for m in state.moved]),
            hide_index=True, width="stretch")
    else:
        st.html(ui.empty_state("No classes moved", "Moved classes and their cost are listed here."))
