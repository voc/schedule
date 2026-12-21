import inspect
import os
import sys
from collections.abc import Iterator, Sequence
from datetime import date, datetime, time, timedelta
from functools import cached_property
from importlib import import_module
from pkgutil import iter_modules
from types import ModuleType
from typing import TYPE_CHECKING, ClassVar

import pytz

from voc import (
    GenericConference,
    Location,
    PretalxConference,
    Room,
    Schedule,
    ScheduleDay,
)
from voc.tools import ensure_folders_exist

if TYPE_CHECKING:
    from shifts import Shift, ShiftPlan

# Legacy module-level directory state updated when an instance prepares output dirs.
output_dir: str | None = None
secondary_output_dir: str | None = None
local: bool = False


class Congress:
    """Base class for Chaos Communication Congress editions, schedule sources, and calendar helpers."""

    # Concrete edition metadata declared on subclasses (e.g. Congress40C3).
    NUMBER: int | None = None
    ACRONYM: str | None = None
    YEAR: int | None = None
    VENUE: Location | type[Location] | None = None
    TIMEZONE: str = "Europe/Berlin"

    # Day-part boundaries used for shift naming; each part runs until the next starts.
    DAY_PARTS: ClassVar[dict[str, time]] = {
        "Morning": time(5),
        "Afternoon": time(12),
        "Evening": time(17),
        "Night": time(21),
    }

    # Optional room catalogs and ordered room sequences exposed by the edition.
    Rooms: type | None = None
    Stages: type | None = None
    SoS: type | None = None
    STAGES: Sequence[Room] = ()
    SOS: Sequence[Room] = ()

    # Default schedule URLs populated automatically by __init_subclass__ when YEAR/ACRONYM are set.
    VOC_SCHEDULE: str | None = None
    HUB_SCHEDULE: str | None = None
    SENDEZENTRUM_SCHEDULE: str | None = None

    # Default deployment targets for cron runs.
    TARGETS: tuple[str, ...] = ("filesystem", "c3data")

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        if cls.YEAR is not None:
            if "VOC_SCHEDULE" not in cls.__dict__:
                cls.VOC_SCHEDULE = cls.public_schedule_urls(cls.YEAR, "json")["voc"]
            if "HUB_SCHEDULE" not in cls.__dict__:
                cls.HUB_SCHEDULE = cls.public_schedule_urls(cls.YEAR, "xml")["hub"]
            if cls.ACRONYM is not None and "SENDEZENTRUM_SCHEDULE" not in cls.__dict__:
                cls.SENDEZENTRUM_SCHEDULE = cls.schedules_xml(cls.ACRONYM, cls.YEAR)["sendezentrum"]

    @classmethod
    def _number(cls) -> int:
        if cls.NUMBER is None:
            raise TypeError(f"{cls.__name__} needs NUMBER, for example NUMBER = 40")
        return cls.NUMBER

    @classmethod
    def _acronym(cls) -> str:
        if cls.ACRONYM is None:
            raise TypeError(f"{cls.__name__} needs ACRONYM, for example ACRONYM = '40C3'")
        return cls.ACRONYM

    @classmethod
    def _year(cls) -> int:
        if cls.YEAR is None:
            raise TypeError(f"{cls.__name__} needs YEAR, for example YEAR = 2026")
        return cls.YEAR

    @staticmethod
    def event_dates(year: int) -> tuple[date, date]:
        """Return the inclusive programme dates for a Congress edition."""
        return date(year, 12, 27), date(year, 12, 30)

    @classmethod
    def day(cls, number: int) -> date:
        """Return the calendar date for a congress day number (day 1 = first programme day, day 0 = build-up)."""
        return cls.event_dates(cls._year())[0] + timedelta(days=number - 1)

    @classmethod
    def day_number(cls, day: date) -> int:
        """Return the congress day number for a calendar date (inverse of day())."""
        return (day - cls.event_dates(cls._year())[0]).days + 1

    @classmethod
    def day_part(cls, start: time, end: time) -> str:
        """Return the DAY_PARTS name with the largest overlap for [start, end), preferring the earlier part on a tie."""
        if not cls.DAY_PARTS or len(set(cls.DAY_PARTS.values())) < len(cls.DAY_PARTS):
            raise ValueError(f"{cls.__name__}.DAY_PARTS needs at least one part and a start of its own for each")

        def seconds(moment: time) -> int:
            return moment.hour * 3600 + moment.minute * 60 + moment.second

        day = 24 * 3600
        parts = sorted(cls.DAY_PARTS.items(), key=lambda part: part[1])
        begin, finish = seconds(start), seconds(end)
        if finish < begin:
            finish += day
        elif finish == begin:
            # Zero-length intervals fall into the day part containing `start`.
            finish += 1

        shares = {}
        # Check across adjacent days so intervals starting before the first day part or ending past midnight match.
        for midnight in (-day, 0, day):
            for index, (name, opening) in enumerate(parts):
                closing = parts[(index + 1) % len(parts)][1]
                lower = midnight + seconds(opening)
                upper = midnight + seconds(closing)
                if upper <= lower:
                    upper += day
                overlap = min(finish, upper) - max(begin, lower)
                if overlap > 0:
                    shares[name] = shares.get(name, 0) + overlap
        return max(shares, key=shares.get)

    @classmethod
    def tz(cls):
        """Return the pytz timezone configured for this Congress edition."""
        return pytz.timezone(cls.TIMEZONE)

    @classmethod
    def shift_day(cls, index: int, day: date, start: time | None = None) -> ScheduleDay:
        """Return a contiguous 24-hour ScheduleDay starting at `start` (default: earliest DAY_PARTS boundary)."""
        opening_time = min(cls.DAY_PARTS.values()) if start is None else start
        zone = cls.tz()
        opening = zone.localize(datetime.combine(day, opening_time))
        closing = zone.localize(datetime.combine(day + timedelta(days=1), opening_time))
        return ScheduleDay(json={
            "index": index + 1,
            "date": day.isoformat(),
            "day_start": opening.isoformat(),
            "day_end": closing.isoformat(),
            "rooms": {},
        })

    @classmethod
    def shift_schedule(cls, title: str, shifts: Sequence["Shift"]) -> Schedule:
        """Create an empty Schedule spanning the congress dates and every day a shift starts on."""
        first_day, last_day = cls.event_dates(cls._year())
        # Shift days start at the earliest DAY_PARTS boundary so post-midnight shifts belong to the previous day.
        day_start = min(cls.DAY_PARTS.values())
        days = [(shift.ts_start - timedelta(hours=day_start.hour, minutes=day_start.minute)).date() for shift in shifts]
        # Start on Day 0 (day before the programme) at the latest, matching 39C3 block schedules.
        first = min([first_day - timedelta(days=1), *days])
        last = max([last_day, *days])
        count = (last - first).days + 1
        zone = cls.tz()

        schedule = Schedule(
            version=datetime.now().strftime("%Y-%m-%d %H:%M"),
            conference={
                "acronym": cls._acronym().lower(),
                "title": title,
                "start": first.isoformat(),
                "end": last.isoformat(),
                "daysCount": count,
                "timeslot_duration": "00:15",
                "time_zone_name": zone.zone,
            },
        )
        # Schedule defaults to 23-hour days, leaving a 1-hour gap; shift schedules need contiguous 24-hour days.
        schedule["conference"]["days"] = [cls.shift_day(index, first + timedelta(days=index), day_start) for index in range(count)]
        return schedule

    @classmethod
    def shift_plans(cls) -> dict[str, type["ShiftPlan"]]:
        """Discover all concrete ShiftPlan subclasses for this Congress edition."""
        from shifts import load_plans

        return load_plans(cls._acronym())

    @staticmethod
    def public_schedule_urls(year: int, extension: str) -> dict[str, str]:
        """Public event API schedule URLs, usable without instantiating Congress."""
        hub = f"https://api.events.ccc.de/congress/{year}/schedule.{extension}"
        return {"voc": f"{hub}?room.tags=voc", "hub": hub}

    @staticmethod
    def schedules_xml(xc3: str, year: int) -> dict[str, str | tuple[str, str]]:
        """XML schedule feed URLs (and token env var names where authenticated) for a Congress edition."""
        return {
            **Congress.public_schedule_urls(year, "xml"),
            "sendezentrum": f"https://pretalx.c3voc.de/{xc3.lower()}-sendezentrum/schedule/export/schedule.xml",
            "cfp": (f"https://cfp.cccv.de/api/events/{xc3}/schedules/latest/exporters/schedule.xml", "PRETALX_TOKEN"),
            "music": (f"https://cfp.cccv.de/api/events/{xc3}-chaos-computer-music-club/schedules/latest/exporters/schedule.xml", "PRETALX_TOKEN"),
            "punk": (f"https://cfp.cccv.de/api/events/{xc3}-call-for-punk/schedules/latest/exporters/schedule.xml", "PRETALX_TOKEN"),
        }

    def __init__(
        self,
        nr: int | None = None,
        xc3: str | None = None,
        year: int | None = None,
        *,
        prepare_dirs: bool = True,
    ) -> None:
        self.number = self._number() if nr is None else nr
        self.acronym = self._acronym() if xc3 is None else xc3
        self.year = self._year() if year is None else year

        urls = self.public_schedule_urls(self.year, "json")
        self.voc = GenericConference(
            url=urls["voc"],
            data={"name": "fahrplan + Sendezentrum Bühne"},
        )
        self.hub = GenericConference(
            url=urls["hub"],
            data={"name": "hub"},
        )

        start, end = self.event_dates(self.year)
        self.base_schedule = Schedule(
            conference={
                "url": f"https://events.ccc.de/congress/{self.year}/",
                "acronym": self.acronym,
                "title": f"{self.number}th Chaos Communication Congress",
                "start": f"{start}T09:30:00+00:00",
                "end": f"{end}T17:30:00+00:00",
                "daysCount": (end - start).days + 1,
                "timeslot_duration": "00:10",
                "time_zone_name": self.TIMEZONE,
            },
            version=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )

        self.loaded_schedules: dict[str, Schedule] = {}
        self.targets: list[str] = list(self.TARGETS)
        self.rooms: dict[str, Room] = {}
        self.channels: dict[str, object] = {}

        self.output_dir: str | None = None
        self.secondary_output_dir: str | None = None
        self.local: bool = False
        if prepare_dirs:
            self._prepare_output_dirs(self.acronym)

    @cached_property
    def main_cfp(self) -> PretalxConference:
        """Main CfP Pretalx conference source (lazily initialized on first access)."""
        return PretalxConference(
            url=f"https://cfp.cccv.de/{self.acronym}",
            data={"name": "fahrplan"},
            use_token=True,
        )

    @cached_property
    def sendezentrum(self) -> PretalxConference:
        """Sendezentrum Pretalx conference source (lazily initialized on first access)."""
        return PretalxConference(
            url=f"https://pretalx.c3voc.de/{self.acronym}-sendezentrum",
            data={"name": "sendezentrum"},
        )

    @cached_property
    def music(self) -> PretalxConference:
        """Chaos Computer Music Club Pretalx source (lazily initialized on first access)."""
        return PretalxConference(
            url=f"https://cfp.cccv.de/{self.acronym}-chaos-computer-music-club",
            data={"name": "music"},
            use_token=True,
        )

    @cached_property
    def punk(self) -> PretalxConference:
        """Call for Punk Pretalx source (lazily initialized on first access)."""
        return PretalxConference(
            url=f"https://cfp.cccv.de/{self.acronym}-call-for-punk",
            data={"name": "punk"},
            use_token=True,
        )

    @cached_property
    def subconferences(self) -> list[GenericConference]:
        """Subconference sources merged alongside the main schedule."""
        return [self.music, self.punk]

    @property
    def start_date(self) -> date:
        """First inclusive programme date of this Congress edition."""
        return self.event_dates(self.year)[0]

    @property
    def end_date(self) -> date:
        """Last inclusive programme date of this Congress edition."""
        return self.event_dates(self.year)[1]

    @property
    def EventStart(self) -> date:
        """Backwards-compatible alias for `start_date`."""
        return self.start_date

    @property
    def EventEnd(self) -> date:
        """Backwards-compatible alias for `end_date`."""
        return self.end_date

    def _prepare_output_dirs(self, xc3: str) -> None:
        global output_dir, secondary_output_dir, local
        output_dir = "/srv/www/" + xc3
        secondary_output_dir = "./" + xc3
        if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
            output_dir = sys.argv[1]
        elif not os.path.exists(output_dir) and not os.path.exists(secondary_output_dir) and os.path.basename(os.getcwd()) == xc3:
            # Caller already chdir'd into the local <xc3> directory.
            secondary_output_dir = "."

        local = ensure_folders_exist(output_dir, secondary_output_dir)
        self.output_dir = output_dir
        self.secondary_output_dir = secondary_output_dir
        self.local = local

    @staticmethod
    def _edition_modules() -> Iterator[ModuleType]:
        package = import_module("ccc")
        for info in iter_modules(package.__path__):
            if not info.ispkg:
                continue
            edition = import_module(f"{package.__name__}.{info.name}")
            yield edition
            for sub in iter_modules(edition.__path__, prefix=f"{edition.__name__}."):
                if not sub.ispkg:
                    yield import_module(sub.name)

    @classmethod
    def load_congresses(cls) -> dict[str, type["Congress"]]:
        """Discover all concrete Congress edition subclasses under ccc.<edition>, keyed by ACRONYM."""
        editions: dict[str, type[Congress]] = {}
        seen_classes: dict[str, type[Congress]] = {}
        for module in cls._edition_modules():
            for name, edition in inspect.getmembers(module, inspect.isclass):
                # Ignore imported classes and aliases so each edition is registered once.
                if edition.__module__ != module.__name__ or name != edition.__name__:
                    continue
                if edition is cls or not issubclass(edition, cls) or inspect.isabstract(edition):
                    continue
                edition._number()
                acronym = edition._acronym()
                edition._year()
                if name in seen_classes:
                    other = seen_classes[name].__module__
                    raise ValueError(f"Congress {name} defined in both {other} and {module.__name__}")
                if acronym in editions:
                    other = editions[acronym].__module__
                    raise ValueError(f"Congress acronym {acronym} defined in both {other} and {module.__name__}")
                seen_classes[name] = edition
                editions[acronym] = edition
        return editions

    @classmethod
    def load_congress(cls, event: str) -> type["Congress"]:
        """Return the discovered Congress edition class for `event` (e.g. '40C3', case-insensitive)."""
        editions = cls.load_congresses()
        if event in editions:
            return editions[event]
        folded = {acronym.casefold(): edition for acronym, edition in editions.items()}
        key = event.casefold()
        if key in folded:
            return folded[key]
        available = ", ".join(sorted(editions)) or "(none)"
        raise ValueError(f"Unknown congress {event!r}. Available: {available}")


__all__ = ["Congress"]
