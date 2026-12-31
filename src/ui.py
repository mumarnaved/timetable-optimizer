"""Looks of the app: CSS and small HTML pieces. No AI logic lives here.

Every value that comes from a data file goes through escape(), so an uploaded
file cannot add its own HTML to the page.
"""
from html import escape

from src.models import BLOCKED_SLOTS, DAYS, SLOT_TIMES, occupied_slots

DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday"}
# 60% white, 30% navy (#0f172a), 10% teal (#0f857a, light #3fbfae)
CSS = """<style>
.block-container {max-width: 1240px; padding-top: 1.6rem;}
.st-key-hero {background: #0f172a; border-radius: 1rem; padding: 1.8rem 2rem 1.6rem; color: #fff;}
.hero h1 {font-family: Poppins, sans-serif; font-size: 2.4rem; line-height: 1.15; font-weight: 700; letter-spacing: -.02em; margin: 0; padding: 0; color: #fff;}
.hero h1 em {font-style: normal; color: #3fbfae;}
.hero p {margin: .5rem 0 0; color: #cbd5e1; max-width: 60ch;}
.hero .team, .hero .data {font-size: .82rem; max-width: none;}
.st-key-hero [data-testid="stButton"] button:hover:enabled {background: #12a093; border-color: #12a093;}
.hero .data {color: #fff;}

[data-testid="stButton"] button, [data-testid="stDownloadButton"] button {position: relative; overflow: hidden; min-height: 2.9rem; font-weight: 600; transition: transform .18s ease, box-shadow .18s ease, background-color .18s ease, color .18s ease, border-color .18s ease;}
[data-testid="stButton"] button:hover:enabled, [data-testid="stDownloadButton"] button:hover:enabled {transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15,23,42,.18);}
[data-testid="stButton"] button:active:enabled, [data-testid="stDownloadButton"] button:active:enabled {transform: scale(.97); box-shadow: none;}
[data-testid="stButton"] button::after, [data-testid="stDownloadButton"] button::after {content: ""; position: absolute; top: 0; bottom: 0; left: -60%; width: 40%; background: linear-gradient(100deg, transparent, rgba(255,255,255,.35), transparent); transform: skewX(-18deg);}
[data-testid="stButton"] button:hover::after, [data-testid="stDownloadButton"] button:hover::after {left: 120%; transition: left .55s ease;}
[data-testid="stButtonGroup"] button {transition: background-color .22s ease, color .22s ease, border-color .22s ease, transform .15s ease;}
[data-testid="stButtonGroup"] button:active {transform: scale(.95);}
[role="tab"] {transition: color .2s ease; padding: .5rem .4rem;}
[role="tab"] p {font-family: Poppins, sans-serif; font-weight: 600; font-size: 1rem;}
[role="tabpanel"] {animation: rise .35s ease both;}
[data-testid="stSelectbox"] input {caret-color: transparent; cursor: pointer;}
[data-testid="stSelectbox"] [role="combobox"], [data-testid="stSelectbox"] div {cursor: pointer;}

.cards {display: grid; grid-template-columns: 1.4fr repeat(4, 1fr); gap: .9rem;}
.card {background: #fff; border: 1px solid #dbe3ec; border-radius: .9rem; padding: 1rem 1.1rem; animation: rise .4s ease both; transition: transform .18s ease, box-shadow .18s ease;}
.card:hover {transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15,23,42,.1);}
.card:nth-child(2) {animation-delay: .05s;} .card:nth-child(3) {animation-delay: .1s;}
.card:nth-child(4) {animation-delay: .15s;} .card:nth-child(5) {animation-delay: .2s;}
.card .name {font-size: .82rem; color: #475569;}
.card .value {font-family: Poppins, sans-serif; font-size: 1.6rem; font-weight: 700; margin: .1rem 0 .5rem;}
.card.main {background: #0f172a; border-color: #0f172a; color: #fff;}
.card.main .name, .card.main .note {color: #cbd5e1;}
.card.main .value {font-size: 2.1rem; margin-bottom: 0;}
.card .note {font-size: .8rem;}
.bar {height: 6px; border-radius: 3px; background: #e7edf3; overflow: hidden;}
.bar i {display: block; height: 100%; background: #0f857a; border-radius: 3px; transform-origin: left; animation: grow .7s ease .15s both;}

.key {display: flex; gap: 1.2rem; flex-wrap: wrap; font-size: .8rem; color: #475569;}
.key span::before {content: ""; display: inline-block; width: .8rem; height: .8rem; border-radius: .25rem; margin-right: .4rem; vertical-align: -1px; background: #eef2f7; border: 1px solid #b9c6d5; box-sizing: border-box;}
.key .lab::before {background: #334155; border-color: #334155;} .key .moved::before {background: #0f857a; border-color: #0f857a;}
.week {overflow-x: auto; background: #fff; border: 1px solid #dbe3ec; border-radius: .9rem;}
.week table {width: 100%; min-width: 820px; border-collapse: collapse; table-layout: fixed; margin: 0;}
.week th, .week td {border: 1px solid #e7edf3; padding: .35rem; vertical-align: top; text-align: left;}
.week thead th {font-family: Poppins, sans-serif; font-size: .88rem; font-weight: 600; padding: .75rem .7rem; background: #0f172a; border-color: #0f172a; color: #fff;}
.week tbody th {font-size: .76rem; font-weight: 500; color: #475569; padding: .6rem .7rem; white-space: nowrap;}
.week col.time {width: 112px;}
.week td {height: 78px;}
.class {height: 100%; min-height: 66px; box-sizing: border-box; border-radius: .55rem; padding: .5rem .65rem; font-size: .78rem; line-height: 1.4; background: #eef2f7; color: #334155; transition: transform .18s ease, box-shadow .18s ease;}
.class:hover {transform: translateY(-2px); box-shadow: 0 8px 18px rgba(15,23,42,.18);}
.class b {display: block; font-family: Poppins, sans-serif; font-size: .84rem; font-weight: 600; color: #0f172a;}
.class.lab {background: #334155; color: #e2e8f0;} .class.lab b {color: #fff;}
.class.moved {background: #0f857a; color: #fff; animation: pop .45s ease both;} .class.moved b {color: #fff;}
.blocked {background: repeating-linear-gradient(135deg, #f6f8fb 0 6px, #e9eef4 6px 12px); color: #475569; font-size: .8rem; text-align: center !important; vertical-align: middle !important;}
.empty {border: 1px dashed #b9c6d5; border-radius: .9rem; padding: 2.4rem 1.5rem; text-align: center; color: #475569;}
.empty b {display: block; font-family: Poppins, sans-serif; font-weight: 600; font-size: 1.15rem; color: #0f172a; margin-bottom: .3rem;}
.skeleton {background: linear-gradient(90deg, #e7edf3 25%, #f6f8fb 50%, #e7edf3 75%); background-size: 200% 100%; animation: shimmer 1.3s linear infinite; border-radius: .9rem;}
.waiting {color: #475569; margin: 0 0 .8rem;}
@keyframes shimmer {from {background-position: 200% 0;} to {background-position: -200% 0;}}
@keyframes rise {from {opacity: 0; transform: translateY(10px);} to {opacity: 1; transform: none;}}
@keyframes grow {from {transform: scaleX(0);} to {transform: none;}}
@keyframes pop {0% {transform: scale(.92);} 60% {transform: scale(1.03);} 100% {transform: none;}}
@media (max-width: 900px) {.cards {grid-template-columns: 1fr 1fr;} .card.main {grid-column: 1 / -1;} .hero h1 {font-size: 1.8rem;}}
@media (prefers-reduced-motion: reduce) {*, *::after {animation: none !important; transition: none !important;}}
</style>"""


def hero(team, dataset_line=""):
    return ('<div class="hero"><h1>University <em>Timetable</em> Optimizer</h1>'
            '<p>Makes a clash-free timetable, scores it, and repairs it when something changes.</p>'
            f'<p class="team">{escape(team)}</p><p class="data">{escape(dataset_line)}</p></div>')


def empty_state(title, text):
    return f'<div class="empty"><b>{escape(title)}</b>{escape(text)}</div>'


def skeleton(message):
    """Grey moving shapes in the place of the scores and the timetable."""
    cards = '<div class="skeleton" style="height:104px"></div>' * 5
    return (f'<p class="waiting" role="status">{escape(message)}</p><div class="cards">{cards}</div>'
            '<div class="skeleton" style="height:420px;margin-top:1.2rem"></div>')


def score_cards(total, note, scores):
    """scores: list of (name, value from 0 to 1)."""
    cards = [f'<div class="card main"><div class="name">Utility score</div>'
             f'<div class="value">{total:.1f} / 100</div><div class="note">{escape(note)}</div></div>']
    for name, value in scores:
        cards.append(f'<div class="card"><div class="name">{escape(name)}</div>'
                     f'<div class="value">{value * 100:.0f}%</div>'
                     f'<div class="bar"><i style="width:{value * 100:.0f}%"></i></div></div>')
    return f'<div class="cards">{"".join(cards)}</div>'


def colour_key():
    return ('<div class="key"><span>Lecture</span><span class="lab">Lab</span>'
            '<span class="moved">Moved in the last repair</span></div>')


def week_table(dataset, timetable, owner, moved=()):
    """Week view of one section, teacher or room. A lab fills two rows."""
    cells, covered = {}, set()
    for sid, place in timetable.items():
        s = dataset.sessions[sid]
        if owner not in (s.section_id, s.teacher_id, place.room_id):
            continue
        slots = occupied_slots(s.type, place.start_slot)
        covered.update(slots[1:])
        look = "moved" if sid in moved else s.type
        cells[place.start_slot] = (
            f'<td rowspan="{len(slots)}"><div class="class {look}"><b>{escape(s.course)}</b>'
            f'{s.type.capitalize()}, room {escape(place.room_id)}<br>'
            f'{escape(s.section_id)}, {escape(dataset.teachers[s.teacher_id].name)}'
            f'{"<br>Moved" if sid in moved else ""}</div></td>')

    rows = []
    for number, hours in SLOT_TIMES.items():
        row = [f"<th scope='row'>{hours}</th>"]
        for day in DAYS:
            slot = f"{day}{number}"
            if slot in cells:
                row.append(cells[slot])
            elif slot in BLOCKED_SLOTS:
                row.append('<td class="blocked">Jumma</td>')
            elif slot not in covered:
                row.append("<td></td>")
        rows.append(f"<tr>{''.join(row)}</tr>")
    head = "".join(f"<th scope='col'>{DAY_NAMES[day]}</th>" for day in DAYS)
    return ('<div class="week"><table><colgroup><col class="time"></colgroup>'
            f"<thead><tr><th scope='col'>Time</th>{head}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")
