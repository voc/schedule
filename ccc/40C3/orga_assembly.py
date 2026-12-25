"""40C3 Orga Assembly schedule importer (team meetings & workshops xlsx)."""

import os
from datetime import datetime, timedelta

import requests

from locations.hmc import HMC
from voc import Event, Logger, Room, Schedule
from voc import tools as voc_tools
from voc.spreadsheet import parse_date, parse_time, read_xlsx_rows

from .edition import Congress40C3
from .rooms import Assemblies, Crews, SoS, Stages

OTHER_ASSEMBLY_ROOMS = {
    "Späti x Komona": Assemblies.SPAETI,
}

ORGA_ASSEMBLY_ROOM_MAP = {
    "Besprechungsraum FO ZG": HMC.Office.EO_BESPRECHUNGSRAUM_FO_ZG,
    "A4.3": HMC.Meeting.A4_3,
    "Kopenhagen 3": HMC.Conference.KOPENHAGEN_3,
    "FOC": Crews.FOC,
    "Prag": SoS.PRAG,
    "Shanghai": SoS.SHANGHAI,
    "St. Petersburg": SoS.PETERSBURG,
    "SoS Workshop A1.a": SoS.A1a,
    "SoS Lecture A1.b": SoS.A1b,
}

# Spreadsheet "Sprache" values used as event language.
ORGA_ASSEMBLY_LANGUAGES = {"de", "en", "de/en", "en/de"}


def find_room(room_name, log: Logger | None = None) -> tuple[Room, str]:
    """Resolve an Orga Assembly spreadsheet room name to a (Room, group) pair."""
    logger = log or Logger(__name__)

    mapped_room = ORGA_ASSEMBLY_ROOM_MAP.get(room_name)
    if mapped_room:
        return (mapped_room, "orga")

    mapped_room = OTHER_ASSEMBLY_ROOMS.get(room_name)
    if mapped_room:
        return (mapped_room, "other")

    if isinstance(room_name, str):
        needle = room_name.strip().casefold()
        for room in ORGA_ASSEMBLY_ROOM_MAP.values():
            if room.name.casefold() == needle:
                return (room, "orga")
        for room in OTHER_ASSEMBLY_ROOMS.values():
            if room.name.casefold() == needle:
                return (room, "other")
        for stage in Stages:
            if stage.name.casefold() == needle:
                return (stage, "ccc")

    logger.warning(f" Room {room_name!r} not found in any mapping or stages, creating a (temporary) new room")
    return (Room(name=room_name, guid=voc_tools.gen_uuid(f"{Congress40C3.ACRONYM}-orga-room-{room_name}")), "temp")


def create_orga_assembly_schedule(log: Logger | None = None) -> None:
    """Orga Assembly schedule (team meetings & workshops) from the crew sessions xlsx."""
    logger = log or Logger(__name__)

    # Download URL of "crew_sessions/40C3 Teammeetings und Workshops.xlsx" read-only share, set in .env.
    url = os.getenv("ORGA_MEETINGS_XLSX_URL")
    if not url:
        logger.warning(" ORGA_MEETINGS_XLSX_URL not set, skipping orga assembly schedule")
        return

    r = requests.get(url, timeout=30)
    r.raise_for_status()
    rows = read_xlsx_rows(r.content)

    xc3 = Congress40C3.ACRONYM
    tz = Congress40C3.tz()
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
            logger.warning(f" Skipping orga assembly row {row}: {e!r}")
            continue

        title = row.get("Titel")
        if not title or not any(c.isalnum() for c in title):
            # Also skip placeholders like '???', which would yield an empty slug.
            logger.warning(f" Skipping orga assembly row without title: {row}")
            continue

        if row.get("HUB-Link"):
            # Already a self-organized session on the hub, so it is in the merged schedule anyway.
            logger.info(f" Skipping orga assembly row with hub link: {title}")
            continue

        room_name = row.get("Raum") or "TBA"
        if room_name not in rooms:
            room, assembly = find_room(room_name, log=logger)
            rooms[room_name] = room
            # add_event() only creates the room on the day, the conference room list needs add_room().
            if assembly == "orga":
                schedule.add_room(room)
        else:
            room = rooms[room_name]

        language = (row.get("Sprache") or "").strip().lower().replace("/", ", ") or None
        if language and language not in ORGA_ASSEMBLY_LANGUAGES:
            logger.warning(f" Ignoring unknown language {language!r} of orga assembly event {title!r}")
            language = None

        guid = row.get("GUID") or voc_tools.gen_uuid(f"{xc3}-orga-{start.isoformat()}-{room_name}-{title}")
        schedule.add_event(Event(
            type="meeting",
            guid=guid,
            code=voc_tools.gen_code(guid),
            title=title,
            start=start,
            end=start + timedelta(minutes=duration),
            room=room,
            track=row.get("Team") or None,
            assembly=row.get("Assembly") or None,
            language=language,
            data={},
        ), {"slug_dashes": True})

    schedule.print_stats()
    schedule.export("orga-assembly.schedule.json")


__all__ = [
    "ORGA_ASSEMBLY_LANGUAGES",
    "ORGA_ASSEMBLY_ROOM_MAP",
    "OTHER_ASSEMBLY_ROOMS",
    "create_orga_assembly_schedule",
    "find_room",
]
