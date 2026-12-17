#!/usr/bin/env -S uv run
# -*- coding: UTF-8 -*-

import os
import inspect
import zipfile
import io
import re
import requests
import dateutil
import xml.etree.ElementTree as ET
from datetime import datetime, time, timedelta
import pytz
import optparse
from voc import (
    Event,
    Room,
    Schedule,
    Logger,
)
from voc.c3data import C3data
from git import Repo

# from voc.schedule import set_validator_filter
from voc.tools import (
    commit_changes_if_something_relevant_changed,
    git,
    write,
    gen_uuid,
    gen_code,
)

from congress import Congress, Congress_HMC
from locations.mhc import MHC

x = 40
xc3 = "40C3"
year = 2026

Stages = Congress_HMC.Stages
# lecture halls/stages, in VOC stream order s1..s6
STAGES = [
    Stages.ACCESS,
    Stages.DISTRIBUTE,
    Stages.FORK,
    Stages.INSPECT,
    Stages.MODIFY,
    Stages.SZB,
]
Rooms = Congress_HMC.Rooms

tz = pytz.timezone("Europe/Amsterdam")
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



def create_buildupteardown_schedule():
    """Build-up & teardown shift schedule for VOC."""
    buildupteardown_schedule = Schedule.from_template(f"{xc3} C3VOC BuildUp & Teardown", xc3, year, 12, 18, days_count=14)
    rooms = [
        *STAGES,
        Rooms.VO, Rooms.VHD,
    ]
    buildupteardown_schedule.add_rooms(rooms)

    config = {
        "2026-12-19": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-20": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-21": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-22": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-23": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-24": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-25": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-26": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "20:00:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-30": [
            {"start": "17:30:00", "end": "19:00:00", "title": "Afternoon"},
            {"start": "19:30:00", "end": "00:00:00", "title": "Evening"},
            {"start": "00:00:00", "end": "03:00:00", "title": "Night"}
        ],
        "2026-12-31": [
            {"start": "09:00:00", "end": "13:00:00", "title": "Morning"},
            {"start": "13:30:00", "end": "19:00:00", "title": "Afternoon"},
        ],
    }

    i = -1
    # for each day
    for day in config:
        i += 1
        j = 0
        # for each block
        for b in config[day]:
            j += 1
            # for each room
            for r in rooms:
                start = dateutil.parser.parse(f"{day}T{b['start']}+01:00")
                end = dateutil.parser.parse(f"{day}T{b['end']}+01:00")
                # fix end, if after midnight
                if (end - start).total_seconds() <= 0:
                    end += dateutil.relativedelta.relativedelta(days=1)

                buildupteardown_schedule.add_event(Event(
                    title=f"{i if i else ''} {b['title']} {r.char}".strip(),
                    start=start,
                    end=end,
                    guid=gen_uuid(f"{xc3}-btd_{i}{j}{r.char}"),
                    room=r,
                    type="buildupteardown",
                    # TODO why do we need an empty dict here? Otherwise no new instances are created
                    data={}
                ))

    buildupteardown_schedule.export("buildupteardown")

def create_block_schedule():
    """Block schedule for VOC."""
    block_schedule = Schedule.from_template(
        f"{xc3} Saal Blöcke", xc3, year, 12, 26, days_count=5
    )
    block_schedule = Schedule.from_template(f"{xc3} Saal Blockschichten", xc3, year, 12, 26, days_count=5)
    rooms = [
        *STAGES,
        Rooms.VO, Rooms.VHD,
        Rooms.E
    ]

    block_schedule.add_rooms(rooms)
    
    config = {
        "2026-12-26": [
            {"start": "14:30:00", "end": "19:00:00", "title": "Aufbau"}
        ],

        "2026-12-27": [
            {"start": "10:00:00", "end": "14:30:00", "title": "Morning"},
            {"start": "14:30:00", "end": "18:15:00", "title": "Afternoon"},
            #{"start": "18:15:00", "end": "19:00:00", "title": "Break"},
            {"start": "19:00:00", "end": "23:00:00", "title": "Evening"},
            {"start": "23:00:00", "end": "02:00:00", "title": "Night"}
        ],

        "2026-12-28": [
            {"start": "09:30:00", "end": "14:30:00", "title": "Morning"},
            {"start": "14:30:00", "end": "18:15:00", "title": "Afternoon"},
            #{"start": "18:15:00", "end": "19:00:00", "title": "Break"},
            {"start": "19:00:00", "end": "23:00:00", "title": "Evening"},
            {"start": "23:00:00", "end": "03:00:00", "title": "Night"}
        ],

        "2026-12-29": [
            {"start": "09:00:00", "end": "14:30:00", "title": "Morning"},
            {"start": "14:30:00", "end": "18:30:00", "title": "Afternoon"},
            #{"start": "18:15:00", "end": "19:00:00", "title": "Break"},
            {"start": "19:00:00", "end": "23:00:00", "title": "Evening"},
            {"start": "23:00:00", "end": "03:00:00", "title": "Night"}
        ],

        "2026-12-30": [
            {"start": "10:00:00", "end": "14:30:00", "title": "Morning"},
            {"start": "14:30:00", "end": "17:00:00", "title": "Afternoon"}
        ],
    }

    i = -1
    # for each day
    for day in config:
        i += 1
        j = 0
        # for each block
        for b in config[day]:
            j += 1
            # for each room
            for r in rooms:
                start = dateutil.parser.parse(f"{day}T{b['start']}+01:00")
                end = dateutil.parser.parse(f"{day}T{b['end']}+01:00")
                # fix end, if after midnight
                if (end - start).total_seconds() <= 0:
                    end += dateutil.relativedelta.relativedelta(days=1)

                block_schedule.add_event(
                    Event(
                        title=f"{i if i else ''} {b['title']} {r.char}".strip(),
                        start=start,
                        end=end,
                        guid=gen_uuid(f"{xc3}-{i}{j}{r.char}"),
                        room=r,
                        type="block",
                        # TODO why do we need an empty dict here? Otherwise no new instances are created
                        data=dict()
                    )
                )

    #block_schedule.print_stats()
    block_schedule.export("block")


# Orga Assembly: team meetings & workshops, maintained by the crew sessions team in
# "crew_sessions/40C3 Teammeetings und Workshops.xlsx" on cloud.cccv.de.
# Download URL of its read-only share (…/s/<token>/download), set in .env
ORGA_MEETINGS_XLSX_URL = os.getenv("ORGA_MEETINGS_XLSX_URL")

# spreadsheet "Raum" value → Room; values not listed here become plain rooms named as written.
# Rooms that are also in the merged schedule use its names and guids
ORGA_ASSEMBLY_ROOMS = {
    "Vortragsaal": Stages.MODIFY,  # Chicago
    "Vortragssaal": Stages.MODIFY,
    "access": Stages.ACCESS,
    "Späti": Rooms.SPAETI,
    "Späti Bühne": Rooms.SPAETI,
    "A4.3": MHC.Meeting.A4_3,
    "Kopenhagen 3": MHC.Conference.KOPENHAGEN_3,
    "Prag": MHC.Conference.PRAG,
    "Shanghai": MHC.Conference.SHANGHAI,
    "St. Petersburg": MHC.Conference.ST_PETERSBURG,
}


def _read_xlsx_rows(data: bytes) -> list[dict[str, str]]:
    """First worksheet of an .xlsx as list of dicts keyed by the header row (stdlib only)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
                strings.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))

    rows = []
    for row in sheet.iter(f"{{{ns['m']}}}row"):
        cells = {}
        for c in row.findall("m:c", ns):
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            t = c.get("t")
            if t == "inlineStr":
                value = "".join(x.text or "" for x in c.iter(f"{{{ns['m']}}}t"))
            else:
                v = c.find("m:v", ns)
                value = v.text if v is not None else ""
                if t == "s":
                    value = strings[int(value)]
            cells[col] = (value or "").strip()
        rows.append(cells)

    if not rows:
        return []
    header = rows[0]
    return [
        {header[col]: value for col, value in r.items() if col in header}
        for r in rows[1:]
        if any(r.values())
    ]


def _xlsx_date(value: str):
    """Date cell: 'DD.MM.YYYY' text or an Excel serial number."""
    if re.fullmatch(r"\d+(\.\d+)?", value):
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    return datetime.strptime(value, "%d.%m.%Y").date()


def _xlsx_time(value: str) -> time:
    """Time cell: fraction of a day (0.5 = 12:00), whole hours ('16') or 'HH:MM'."""
    if ":" in value:
        return datetime.strptime(value[:5], "%H:%M").time()
    f = float(value)
    minutes = round((f if f < 1 else f / 24) * 24 * 60)
    return time(minutes // 60 % 24, minutes % 60)


def create_orga_assembly_schedule():
    """Orga Assembly schedule (team meetings & workshops) from the crew sessions xlsx."""
    if not ORGA_MEETINGS_XLSX_URL:
        log.warning(" ORGA_MEETINGS_XLSX_URL not set, skipping orga assembly schedule")
        return
    r = requests.get(ORGA_MEETINGS_XLSX_URL, timeout=30)
    r.raise_for_status()
    rows = _read_xlsx_rows(r.content)

    schedule = Schedule.from_template(f"{xc3} Orga Assembly", xc3, year, 12, 26, days_count=5)
    rooms = {}

    for row in rows:
        try:
            start = tz.localize(datetime.combine(_xlsx_date(row["Datum"]), _xlsx_time(row["Uhrzeit"])))
            duration = int(float(row["Dauer (min)"]))
        except (KeyError, ValueError) as e:
            log.warning(f" Skipping orga assembly row {row}: {e!r}")
            continue

        title = row.get("Titel")
        if not title:
            log.warning(f" Skipping orga assembly row without title: {row}")
            continue

        room_name = row.get("Raum") or "TBA"
        if room_name not in rooms:
            rooms[room_name] = ORGA_ASSEMBLY_ROOMS.get(room_name) or Room(name=room_name, guid=gen_uuid(f"{xc3}-orga-room-{room_name}"))
            # add_event() only creates the room on the day, the conference room list needs add_room()
            schedule.add_room(rooms[room_name])
        room = rooms[room_name]

        guid = gen_uuid(f"{xc3}-orga-{start.isoformat()}-{room_name}-{title}")
        schedule.add_event(Event(
            title=title,
            start=start,
            end=start + timedelta(minutes=duration),
            guid=guid,
            code=gen_code(guid),
            room=room,
            track=row.get("Team") or None,
            type="meeting",
            data={},
        ))

    schedule.print_stats()
    schedule.export("orga-assembly")


def create_himmel_schedule(fahrplan):
    himmel_schedule = fahrplan.copy("Himmel")
    # TODO: keys must match the room names in the 40C3 fahrplan (hub API)
    himmel_schedule.rename_rooms({r.name: r for r in STAGES})

    def update_guid(e):
        e['guid'] = gen_uuid(f"{xc3}-himmel-evac-{e['guid']}")
        return e
    himmel_schedule.foreach_event(update_guid)
    # TODO: keys must match the room names in the 40C3 fahrplan (hub API)
    #himmel_schedule.rename_rooms({r.name: r for r in STAGES})
    optouts = himmel_schedule.foreach_event(lambda e: e['guid'] if e['do_not_record'] and e['room'] == Stages.SZB.name else None)
    print(f" Removing {len(optouts)} recording optout events from engelsystem sendezentrum schedule")
    for guid in optouts:
        himmel_schedule.remove_event(guid=guid)

    #himmel_schedule.remove_room("Fuse")
    himmel_schedule.print_stats()
    himmel_schedule.export("himmel")


def create_himmel_door_schedule(fahrplan):
    himmel2_schedule = fahrplan.copy("Himmel Door")
    # TODO: keys must match the room names in the 40C3 fahrplan (hub API)
    himmel2_schedule.rename_rooms({r.name: r for r in STAGES})

    #  this workaround is no longer needed --Andi
    #def update_guid(e):
    #    e['guid'] = gen_uuid(f"{xc3}-himmel-door-{e['guid']}")
    #    return e
    #himmel2_schedule.foreach_event(update_guid)

    himmel2_schedule.print_stats()
    himmel2_schedule.export("himmel2")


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
    conference = Congress(x, xc3, year)
    #fahrplan = conference.main_cfp.schedule()
    voc = conference.voc.schedule()

    '''
    if you want to create block and buildupteardown schedules, 
    use -t create_block_schedule and/or -t create_buildupteardown_schedule CLI options
    '''
    # create_block_schedule()
    # create_buildupteardown_schedule()
    create_himmel_schedule(voc)
    create_himmel_door_schedule(voc)
    try:
        create_orga_assembly_schedule()
    except Exception as e:
        log.error(f"Orga assembly schedule failed: {e}")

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

        #fahrplan.foreach_event(lambda e: e.export("events/", "-origin"))
        #everything.foreach_event(lambda e: e.export("events/", "-hub"))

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
