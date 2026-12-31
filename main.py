"""Command line entry point. Run: python main.py --help"""
import argparse
import sys

from src.agent import TimetableAgent
from src.checker import check_timetable
from src.exports import calendar_bytes, next_monday, save_csv
from src.generate_data import SIZES, generate
from src.greedy import greedy_timetable
from src.loader import DataError, load_dataset, load_timetable
from src.models import ALL_SLOTS
from src.repair import HEURISTICS, Disruption
from src.utility import soft_scores, utility


def parse_slots(text):
    """'all', a day such as 'Mon', or slots such as 'Mon1;Mon2'."""
    if text == "all":
        return frozenset(ALL_SLOTS)
    slots = frozenset(s for part in text.split(";") for s in ALL_SLOTS if part in (s, s[:3]))
    if not slots or any(p not in ALL_SLOTS and p not in {s[:3] for s in ALL_SLOTS}
                        for p in text.split(";")):
        raise DataError(f"unknown slots '{text}'. Use all, Mon, or Mon1;Mon2")
    return slots


def show_score(dataset, timetable):
    names = {"S1": "preferred teacher times", "S2": "few gaps",
             "S3": "course spread over days", "S4": "room fit"}
    print(f"Utility: {utility(dataset, timetable):.1f}/100")
    for key, value in soft_scores(dataset, timetable).items():
        print(f"  {key} {names[key]}: {value:.2f}")


def run_new(args):
    generate(args.folder, *SIZES[args.size], seed=args.seed)
    print(f"Created a {args.size} dataset in {args.folder}")
    return 0


def run_info(args):
    dataset = load_dataset(args.dataset)
    labs = sum(s.type == "lab" for s in dataset.sessions.values())
    print(f"Rooms: {len(dataset.rooms)}\nTeachers: {len(dataset.teachers)}\n"
          f"Sections: {len(dataset.sections)}\nSessions: {len(dataset.sessions)} "
          f"({len(dataset.sessions) - labs} lectures, {labs} labs)")
    return 0


def run_check(args):
    violations = check_timetable(load_dataset(args.dataset), load_timetable(args.timetable))
    if not violations:
        print("VALID: no hard rule is broken")
        return 0
    print(f"INVALID: {len(violations)} problem(s)")
    for v in violations:
        print(f"  [{v.rule}] {v.message}")
    return 1


def run_solve(args):
    agent = TimetableAgent.from_folder(args.dataset)
    plan = agent.make_timetable(args.candidates, args.seed, args.time_limit)
    print(f"{plan.status.upper()}: {plan.message}")
    if plan.status != "solved":
        return 1
    show_score(agent.dataset, agent.timetable)
    save_csv(agent.timetable, args.out)
    print(f"Saved to {args.out}")
    return 0


def run_greedy(args):
    dataset = load_dataset(args.dataset)
    timetable, unplaced = greedy_timetable(dataset)
    print(f"Placed {len(timetable)}, could not place {len(unplaced)}: {', '.join(unplaced) or '-'}")
    show_score(dataset, timetable)
    return 1 if unplaced else 0


def run_repair(args):
    agent = TimetableAgent.from_folder(args.dataset)
    timetable = load_timetable(args.timetable)
    problems = check_timetable(agent.dataset, timetable)
    if problems:
        raise DataError(f"the timetable is not valid: {problems[0].message}")
    agent.timetable = timetable
    kind, target = ("room", args.room) if args.room else ("teacher", args.teacher)
    if target not in (agent.dataset.rooms if kind == "room" else agent.dataset.teachers):
        raise DataError(f"unknown {kind} '{target}'")
    plan = agent.handle_disruption(Disruption(kind, target, parse_slots(args.slots)), args.heuristic)
    print(f"{plan.status.upper()}: {plan.message}")
    if plan.status not in ("repaired", "rebuilt"):
        return 1
    print(f"Nodes generated: {plan.result.generated}, expanded: {plan.result.expanded}")
    for m in plan.result.moves:
        s = agent.dataset.sessions[m.session_id]
        print(f"  {m.session_id} {s.course} {s.section_id}: {m.old.room_id} {m.old.start_slot}"
              f" -> {m.new.room_id} {m.new.start_slot} (cost {m.cost}, {m.reason})")
    save_csv(agent.timetable, args.out)
    print(f"Saved to {args.out}")
    return 0


def run_calendar(args):
    dataset = load_dataset(args.dataset)
    if args.owner not in {*dataset.sections, *dataset.teachers, *dataset.rooms}:
        raise DataError(f"unknown section, teacher or room '{args.owner}'")
    timetable = load_timetable(args.timetable)
    problems = check_timetable(dataset, timetable)
    if problems:
        raise DataError(f"the timetable is not valid: {problems[0].message}")
    with open(args.out, "wb") as file:
        file.write(calendar_bytes(dataset, timetable, args.owner, next_monday()))
    print(f"Saved to {args.out}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="University Timetable Optimizer")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, run, text, *positional):
        command = commands.add_parser(name, help=text)
        command.set_defaults(run=run)
        for item in positional:
            command.add_argument(item)
        return command

    new = add("new", run_new, "create a new random dataset", "folder")
    new.add_argument("--size", choices=SIZES, default="small")
    new.add_argument("--seed", type=int, default=1)
    add("info", run_info, "show the size of a dataset", "dataset")
    add("check", run_check, "check a timetable against the hard rules", "dataset", "timetable")
    make = add("solve", run_solve, "make the best timetable", "dataset")
    make.add_argument("--out", default="output/timetable.csv")
    make.add_argument("--seed", type=int, default=0)
    make.add_argument("--candidates", type=int, choices=range(1, 21), default=5, metavar="1-20")
    make.add_argument("--time-limit", type=float, default=60)
    add("greedy", run_greedy, "run the simple baseline", "dataset")
    fix = add("repair", run_repair, "repair after a disruption", "dataset", "timetable")
    target = fix.add_mutually_exclusive_group(required=True)
    target.add_argument("--room")
    target.add_argument("--teacher")
    fix.add_argument("--slots", default="all", help="all, a day (Mon) or slots (Mon1;Mon2)")
    fix.add_argument("--heuristic", choices=HEURISTICS, default="h2")
    fix.add_argument("--out", default="output/repaired.csv")
    calendar = add("calendar", run_calendar, "export an .ics calendar", "dataset", "timetable", "owner")
    calendar.add_argument("--out", default="calendar.ics")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except DataError as error:
        print(f"Data error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
