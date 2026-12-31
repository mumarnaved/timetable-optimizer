"""Demo app. Run: streamlit run app.py"""
import io
import random
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.agent import TimetableAgent
from src.exports import calendar_bytes, next_monday
from src.generate_data import SIZES, generate
from src.greedy import greedy_timetable
from src.loader import DataError, load_dataset
from src.models import ALL_SLOTS, BLOCKED_SLOTS, DAYS, SLOT_TIMES, occupied_slots
from src.repair import Disruption
from src.utility import WEIGHTS, soft_scores, utility

FILES = ("rooms.csv", "teachers.csv", "sections.csv", "classes.csv")
SCORE_NAMES = {"S1": "Preferred times", "S2": "Few gaps", "S3": "Spread over days", "S4": "Room fit"}

st.set_page_config(page_title="University Timetable Optimizer", layout="wide")
st.title("University Timetable Optimizer")
st.caption("Team: Muhammad Umar (F2024376134), Azaan Khan (F2024376114), Nadir Mehmood (F2024376141)")
state = st.session_state


def use_dataset(dataset, name):
    for key in ("agent", "plan", "moved"):
        state.pop(key, None)
    state.dataset, state.name = dataset, name


def grid(dataset, timetable, owner, moved=()):
    """Week view of one section, teacher or room. Moved classes are highlighted."""
    rows = [f"{n}. {t}" for n, t in SLOT_TIMES.items()]
    text = pd.DataFrame("", index=rows, columns=DAYS)
    style = pd.DataFrame("", index=rows, columns=DAYS)
    for slot in BLOCKED_SLOTS:
        text.loc[rows[int(slot[3:]) - 1], slot[:3]] = "Jumma"
    for sid, place in timetable.items():
        s = dataset.sessions[sid]
        if owner not in (s.section_id, s.teacher_id, place.room_id):
            continue
        for slot in occupied_slots(s.type, place.start_slot):
            row = rows[int(slot[3:]) - 1]
            text.loc[row, slot[:3]] = (f"{s.course} ({s.type}) | {s.section_id} | "
                                       f"{place.room_id} | {s.teacher_id}")
            if sid in moved:
                style.loc[row, slot[:3]] = "background-color: #ffd54f; color: #000000"
    return text.style.apply(lambda _: style, axis=None)


with st.sidebar:
    st.header("1. Data")
    source = st.radio("Source", ("Sample", "New random", "Upload"))
    try:
        if source == "Sample":
            name = st.selectbox("Dataset", list(SIZES))
            if state.get("name") != name:
                use_dataset(load_dataset(Path("data") / name), name)
        elif source == "New random":
            size = st.selectbox("Size", list(SIZES))
            if st.button("Create dataset"):
                seed = random.randint(1, 9999)
                with tempfile.TemporaryDirectory() as folder:
                    generate(folder, *SIZES[size], seed=seed)
                    use_dataset(load_dataset(folder), f"random {size}, seed {seed}")
        else:
            uploads = st.file_uploader("The four CSV files", type="csv", accept_multiple_files=True)
            if st.button("Load files"):
                with tempfile.TemporaryDirectory() as folder:
                    for item in uploads:
                        if item.name in FILES:
                            (Path(folder) / item.name).write_bytes(item.getvalue())
                    use_dataset(load_dataset(folder), "uploaded files")
    except DataError as error:
        st.error(f"Data error: {error}")

    st.header("2. Weights")
    weights = {k: st.slider(SCORE_NAMES[k], 0, 100, int(WEIGHTS[k] * 100)) for k in WEIGHTS}
    if not any(weights.values()):
        st.warning("All weights are 0, so the default weights are used.")
        weights = WEIGHTS

if "dataset" not in state:
    st.info("Choose or create a dataset to begin.")
    st.stop()

dataset = state.agent.dataset if "agent" in state else state.dataset
st.caption(f"Dataset: {state.name} | {len(dataset.sections)} sections, {len(dataset.teachers)} teachers, "
           f"{len(dataset.rooms)} rooms, {len(dataset.sessions)} sessions a week")

if st.button("Generate timetable", type="primary"):
    agent = TimetableAgent(state.dataset, weights)
    with st.spinner("Searching..."):
        state.plan = agent.make_timetable(time_limit=30)
    state.moved = []
    state.pop("agent", None)
    if state.plan.status == "solved":
        state.agent = agent
    st.rerun()

if "plan" in state:
    good = state.plan.status in ("solved", "repaired", "rebuilt")
    (st.success if good else st.error)(f"{state.plan.status.capitalize()}: {state.plan.message}")
if "agent" not in state:
    st.stop()

agent = state.agent
baseline, unplaced = greedy_timetable(agent.dataset)
columns = st.columns(5)
columns[0].metric("Utility", f"{utility(agent.dataset, agent.timetable, agent.weights):.1f}/100",
                  help="Greedy baseline on the same data: "
                       f"{utility(agent.dataset, baseline, agent.weights):.1f}, "
                       f"{len(unplaced)} classes without a place")
for column, (key, value) in zip(columns[1:], soft_scores(agent.dataset, agent.timetable).items()):
    column.metric(SCORE_NAMES[key], f"{value:.2f}")

st.subheader("Timetable")
left, right = st.columns(2)
view = left.selectbox("View by", ("Section", "Teacher", "Room"))
owners = {"Section": agent.dataset.sections, "Teacher": agent.dataset.teachers,
          "Room": agent.dataset.rooms}[view]
owner = right.selectbox(view, list(owners))
st.table(grid(agent.dataset, agent.timetable, owner, {m.session_id for m in state.moved}))

saved = io.StringIO()
pd.DataFrame([(sid, p.room_id, p.start_slot) for sid, p in sorted(agent.timetable.items())],
             columns=["session_id", "room_id", "start_slot"]).to_csv(saved, index=False)
left, right = st.columns(2)
left.download_button("Download full timetable (CSV)", saved.getvalue(), "timetable.csv")
right.download_button(f"Download calendar for {owner} (.ics)",
                      calendar_bytes(agent.dataset, agent.timetable, owner, next_monday()),
                      f"{owner}.ics", "text/calendar")

st.subheader("Repair after a disruption")
a, b, c = st.columns(3)
kind = a.selectbox("What is unavailable?", ("room", "teacher"))
target = b.selectbox("Which one?", list(agent.dataset.rooms if kind == "room" else agent.dataset.teachers))
when = c.selectbox("When?", (*DAYS, "All week"))
if st.button("Repair timetable"):
    slots = frozenset(s for s in ALL_SLOTS if when == "All week" or s[:3] == when)
    with st.spinner("Searching for the cheapest repair..."):
        state.plan = agent.handle_disruption(Disruption(kind, target, slots))
    if state.plan.status in ("repaired", "rebuilt"):
        state.moved = state.plan.result.moves
    st.rerun()

if state.moved:
    st.write("Moved classes (highlighted in the timetable):")
    st.dataframe(pd.DataFrame([{
        "Session": m.session_id, "Course": agent.dataset.sessions[m.session_id].course,
        "Section": agent.dataset.sessions[m.session_id].section_id,
        "From": f"{m.old.room_id} {m.old.start_slot}", "To": f"{m.new.room_id} {m.new.start_slot}",
        "Cost": m.cost, "Reason": m.reason} for m in state.moved]), hide_index=True)
