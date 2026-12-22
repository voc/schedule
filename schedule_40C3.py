#!/usr/bin/env -S uv run
# -*- coding: UTF-8 -*-

import inspect
import optparse
import os
from datetime import date, datetime, time, timedelta

import requests
from git import Repo

from ccc import Congress40C3
from locations.hmc import HMC
from shifts import Shift, load_plans
from voc import Event, Logger, Room, Schedule, ScheduleDay
from voc.c3data import C3data
from voc.spreadsheet import parse_date, parse_time, read_xlsx_rows

# from voc.schedule import set_validator_filter
from voc.tools import (
    commit_changes_if_something_relevant_changed,
    gen_code,
    gen_uuid,
    get_id,
    git,
    normalise_string,
    write,
)

xc3 = Congress40C3.ACRONYM

Stages = Congress40C3.Stages
STAGES = Congress40C3.STAGES
SoS = Congress40C3.SoS
Rooms = Congress40C3.Rooms

tz = Congress40C3.tz()
local = False

parser = optparse.OptionParser()
parser.add_option(
    "--task",
    "-t",
    action="append",
    dest="tasks",
    default=[],
    help="Task(s) to perform, repeatable; without -t this help is shown",
)
parser.add_option(
    "--plan",
    action="append",
    dest="plans",
    default=[],
    help="Shift plan class name for -t create_shift_schedules, repeatable; default: all",
)
parser.add_option("--online", action="store_true", dest="online", default=False)
parser.add_option(
    "--fail", action="store_true", dest="exit_when_exception_occours", default=local
)
parser.add_option("--stats", action="store_true", dest="only_stats", default=False)
parser.add_option("--git", action="store_true", dest="git", default=False)
parser.add_option("--debug", action="store_true", dest="debug", default=local)

log = Logger(__name__)
options, args = parser.parse_args()


def main():
    parser.print_help()
    print("\nAvailable tasks (use -t <task>, repeatable):")
    for name, fn in available_tasks().items():
        doc = (inspect.getdoc(fn) or "").split("\n")[0]
        print(f"  {name:<36} {doc}".rstrip())


def shift_day(index: int, day: date, start: time) -> ScheduleDay:
    """Return a contiguous 24-hour ScheduleDay starting at `start`."""
    return Congress40C3.shift_day(index, day, start)


def shift_schedule(title: str, shifts: list[Shift]) -> Schedule:
    """Create an empty Schedule spanning the congress dates and every day a shift starts on."""
    return Congress40C3.shift_schedule(title, shifts)


# Orga Assembly: team meetings & workshops, maintained by the crew sessions team in
# "crew_sessions/40C3 Teammeetings und Workshops.xlsx" on cloud.cccv.de.
# Download URL of its read-only share (…/s/<token>/download), set in .env
ORGA_MEETINGS_XLSX_URL = os.getenv("ORGA_MEETINGS_XLSX_URL")

OTHER_ASSEMBLY_ROOMS = {
    "Späti x Komona": Rooms.SPAETI,
}

ORGA_ASSEMBLY_ROOM_MAP = {
    "Besprechungsraum FO ZG": HMC.Office.EO_BESPRECHUNGSRAUM_FO_ZG,
    "A4.3": HMC.Meeting.A4_3,
    "Kopenhagen 3": HMC.Conference.KOPENHAGEN_3,
    "FOC": Rooms.FOC,

    "Prag": SoS.PRAG,
    "Shanghai": SoS.SHANGHAI,
    "St. Petersburg": SoS.PETERSBURG,
    "SoS Workshop A1.a": SoS.A1a,
    "SoS Lecture A1.b": SoS.A1b,
}


def find_room(room_name):
    mapped_room = ORGA_ASSEMBLY_ROOM_MAP.get(room_name)
    if mapped_room:
        return (mapped_room, 'orga')

    mapped_room = OTHER_ASSEMBLY_ROOMS.get(room_name)
    if mapped_room:
        return (mapped_room, 'other')

    if isinstance(room_name, str):
        for stage in STAGES:
            if stage.name.casefold() == room_name.strip().casefold():
                return (stage, 'ccc')

    log.warning(f" Room {room_name!r} not found in any mapping or stages, creating a (temporary) new room")
    return (Room(name=room_name, guid=gen_uuid(f"{xc3}-orga-room-{room_name}")), 'temp')


# spreadsheet "Sprache" values used as event language
ORGA_ASSEMBLY_LANGUAGES = {"de", "en", "de/en", "en/de"}


def create_orga_assembly_schedule():
    """Orga Assembly schedule (team meetings & workshops) from the crew sessions xlsx."""
    if not ORGA_MEETINGS_XLSX_URL:
        log.warning(" ORGA_MEETINGS_XLSX_URL not set, skipping orga assembly schedule")
        return
    r = requests.get(ORGA_MEETINGS_XLSX_URL, timeout=30)
    r.raise_for_status()
    rows = read_xlsx_rows(r.content)

    schedule = Schedule.from_template(
        f"{xc3} Orga Assembly", xc3, Congress40C3.YEAR, 12, 25, days_count=6, tz=tz.zone
    )  # Tag -1 to Tag 4
    rooms = dict(ORGA_ASSEMBLY_ROOM_MAP)
    schedule.add_rooms(list(rooms.values()))

    for row in rows:
        try:
            start = tz.localize(datetime.combine(parse_date(row["Datum"]), parse_time(row["Uhrzeit"])))
            duration = int(float(row["Dauer (min)"]))
        except (KeyError, ValueError) as e:
            log.warning(f" Skipping orga assembly row {row}: {e!r}")
            continue

        title = row.get("Titel")
        if not title or not any(c.isalnum() for c in title):
            # also placeholders like '???', which would yield an empty slug
            log.warning(f" Skipping orga assembly row without title: {row}")
            continue

        if row.get("HUB-Link"):
            # already a self-organized session on the hub, so it is in the merged schedule anyway
            log.info(f" Skipping orga assembly row with hub link: {title}")
            continue

        room_name = row.get("Raum") or "TBA"
        room = None
        if room_name not in rooms:
            room, assembly = find_room(room_name)
            rooms[room_name] = room
            # add_event() only creates the room on the day, the conference room list needs add_room()
            if assembly == 'orga':
                schedule.add_room(room)
        else:
            room = rooms[room_name]

        language = (row.get("Sprache") or "").strip().lower().replace("/", ", ") or None
        if language and language not in ORGA_ASSEMBLY_LANGUAGES:
            log.warning(f" Ignoring unknown language {language!r} of orga assembly event {title!r}")
            language = None

        guid = row.get("GUID") or gen_uuid(f"{xc3}-orga-{start.isoformat()}-{room_name}-{title}")
        schedule.add_event(Event(
            type="meeting",
            guid=guid,
            code=gen_code(guid),
            title=title,
            start=start,
            end=start + timedelta(minutes=duration),
            room=room,
            track=row.get("Team") or None,
            assembly=row.get("Assembly") or None,
            language=language,
            data={},
        ), {'slug_dashes': True})

    schedule.print_stats()
    schedule.export("orga-assembly.schedule.json")


def create_shift_schedules(feeds: dict | None = None) -> dict[str, type]:
    """Export shift schedules for all 40C3 shift plans (or those selected via --plan)."""
    plans = load_plans(xc3)
    if options.plans:
        unknown = set(options.plans) - plans.keys()
        if unknown:
            available = ", ".join(sorted(plans)) or "(none)"
            parser.error(f"Unknown shift plans: {', '.join(sorted(unknown))}. Available: {available}")
        plans = {name: plans[name] for name in options.plans}

    # Use the plan's module name as export filename prefix and event type (like "block" in 39C3).
    exports = {}
    for name, plan in plans.items():
        export_name = plan.__module__.rsplit(".", 1)[-1]
        if export_name in exports.values():
            other = next(plan_name for plan_name in exports if exports[plan_name] == export_name)
            raise ValueError(f"Shift plans {other} and {name} would both be exported as {export_name}")
        exports[name] = export_name

    # Share a feed cache across plans so each remote schedule URL is fetched once.
    feeds = {} if feeds is None else dict(feeds)
    last_error = None
    for name, plan_class in plans.items():
        print(name)
        export_name = exports[name]
        tmp_prefix = f".{export_name}.tmp"
        try:
            plan = plan_class(feeds=feeds)
            shifts = plan.fitted_shifts
            schedule = shift_schedule(f"{xc3} {plan.title}", shifts)
            slugs = set()
            used_ids = set()
            for shift in shifts:
                room = shift.location
                if not room.guid:
                    # Ensure XML and JSON share the same name-derived room GUID.
                    room = room.use(guid=gen_uuid(room.name))

                title = shift.name or f"{shift.start:%H:%M}-{shift.end:%H:%M}"
                slug = [xc3.lower(), normalise_string(title)]
                if not shift.name or not slug[1] or "-".join(slug) in slugs:
                    # Append a GUID prefix when unnamed, non-alphanumeric, or colliding to satisfy XSD slug rules.
                    slug.append(shift.guid[:8])
                slug = "-".join(filter(None, slug))
                slugs.add(slug)

                event_id = get_id(shift.guid, length=6)
                while event_id in used_ids:
                    event_id += 1
                used_ids.add(event_id)

                schedule.add_room(room)
                schedule.add_event(Event(
                    id=event_id,
                    title=title,
                    slug=slug,
                    start=tz.localize(shift.ts_start),
                    end=tz.localize(shift.ts_end),
                    guid=shift.guid,
                    room=room,
                    type=export_name,
                    # Pass a fresh dict to avoid sharing Event.__init__'s mutable default dict.
                    data={},
                ))

            schedule.export(tmp_prefix)
            for ext in ("json", "xml"):
                os.replace(f"{tmp_prefix}.schedule.{ext}", f"{export_name}.schedule.{ext}")
        except Exception as e:
            for ext in ("json", "xml"):
                tmp_file = f"{tmp_prefix}.schedule.{ext}"
                if os.path.exists(tmp_file):
                    os.unlink(tmp_file)
            log.error(f" Shift plan {name} failed, keeping previous {export_name} schedule: {e}")
            last_error = e

    if last_error is not None:
        raise last_error
    return plans


def available_tasks():
    """Module-level functions callable as task, i.e. without arguments."""
    tasks = {}
    for name, obj in globals().items():
        if name.startswith("_") or name in ("main", "available_tasks"):
            continue
        if not inspect.isfunction(obj) or obj.__module__ != __name__:
            continue
        params = inspect.signature(obj).parameters.values()
        if any(p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in params):
            continue
        tasks[name] = obj
    return tasks


def cron():
    """Default run: fetch hub schedule, export, commit and update c3data."""
    global local
    conference = Congress40C3()
    local = conference.local
    # fahrplan = conference.main_cfp.schedule()
    voc = conference.voc.schedule()
    try:
        create_orga_assembly_schedule()
    except Exception as e:
        log.error(f"Orga assembly schedule failed: {e}")

    try:
        create_shift_schedules(feeds={Congress40C3.VOC_SCHEDULE: voc})
    except Exception as e:
        log.error(f"Shift schedules failed: {e}")

    try:
        everything = conference.hub.schedule()

        '''
        print(f"\n== Main programme (= fahrplan) \n")
        conference.schedule_stats(fahrplan)
        '''

        # to get proper a state, we first have to remove all event files from the previous run
        if not local or options.git:
            git("rm events/*  >/dev/null")
        os.makedirs("events", exist_ok=True)

        # fahrplan.foreach_event(lambda e: e.export("events/", "-origin"))
        # everything.foreach_event(lambda e: e.export("events/", "-hub"))

        write("\nExporting... ")

        # set_validator_filter('strange')
        everything.export("everything")

        print("\nDone")
        print("  hub      version: " + everything.version())

    except Exception as e:
        log.error(f"An error occurred: {e}")
        exit(-1)

    if not local or options.git:
        commit_changes_if_something_relevant_changed(everything)
        # Attention: This method exits the script, if nothing relevant changed
        # TOOD: make this fact more obvious or refactor code

    if not local and "c3data" in conference.targets:
        print("\n== Updating c3data via API…")

        c3data = C3data(everything)
        c3data.process_changed_events(Repo("."), options)


if __name__ == "__main__":
    if len(options.tasks) == 0:
        main()
        exit(0)
    tasks = available_tasks()

    # Change to the xc3 directory (e.g. 40C3) if it exists
    if os.path.exists(xc3):
        os.chdir(xc3)

    for task in options.tasks:
        if task in tasks:
            tasks[task]()
        else:
            log.error(f" Unknown task '{task}', available: {', '.join(tasks)}")
            exit(-2)
