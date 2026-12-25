from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta

from voc import Room, Schedule
from voc.schedulexml import ScheduleXML
from voc.tools import gen_uuid


@dataclass(frozen=True, init=False)
class Shift:
    """Single scheduled shift in a room with stable UUIDv5 identity."""

    date: date
    start: time
    end: time
    location: Room
    name: str | None = None
    source_guid: str | None = None
    generator: str | None = None
    plan: str | None = None  # ShiftPlan subclass name; populated by the plan
    keep_guid: bool = False

    def __init__(
        self,
        date: date,
        start: time,
        end: time,
        location: Room,
        name: str | None = None,
        source_guid: str | None = None,
        generator: str | None = None,
        plan: str | None = None,
        *,
        guid: str | None = None,
        keep_guid: bool = False,
    ) -> None:
        if source_guid is not None and guid is not None and source_guid != guid:
            raise ValueError("Cannot pass different source_guid and guid values")
        object.__setattr__(self, "date", date)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        object.__setattr__(self, "location", location)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "source_guid", source_guid if source_guid is not None else guid)
        object.__setattr__(self, "generator", generator)
        object.__setattr__(self, "plan", plan)
        object.__setattr__(self, "keep_guid", bool(keep_guid))

    @classmethod
    def between(cls, start: datetime, end: datetime, **fields) -> "Shift":
        """Create a shift spanning [start, end). Duration must be > 0 and < 24h."""
        if not timedelta() < end - start < timedelta(days=1):
            raise ValueError(f"Shift must end after start and within a day, got {start} to {end}")
        return cls(date=start.date(), start=start.time(), end=end.time(), **fields)

    @property
    def ts_start(self) -> datetime:
        return datetime.combine(self.date, self.start)

    @property
    def ts_end(self) -> datetime:
        end = datetime.combine(self.date, self.end)
        if self.end < self.start:
            end += timedelta(days=1)
        return end

    @property
    def guid(self) -> str:
        # Preserve imported/planned source_guid across rescheduling; namespace by virtual room, generator, and plan
        # unless keep_guid preserves an explicit source talk GUID as-is.
        guid = self.source_guid or self._generate_guid()
        if self.location.display_guid and self.location.display_guid != self.location.uid:
            guid = gen_uuid(f"{guid}:{self.location.display_guid}")
        if self.generator:
            guid = gen_uuid(f"{guid}:{self.generator}")
        if self.plan and not (self.keep_guid and self.source_guid):
            guid = gen_uuid(f"{guid}:{self.plan}")
        return guid

    def _generate_guid(self) -> str:
        room = self.location
        if not room.guid and not room.name:
            raise ValueError("A shift room needs a GUID or name")

        room_guid = room.guid or gen_uuid(room.name)
        return gen_uuid(f"shift:{self.date}:{self.start}:{self.end}:{room_guid}")

    def moved(self, start: datetime, end: datetime) -> "Shift":
        """Return a copy at [start, end) while preserving the original block's GUID."""
        if not timedelta() < end - start < timedelta(days=1):
            raise ValueError(f"Shift must end after start and within a day, got {start} to {end}")
        return replace(
            self,
            source_guid=self.source_guid or self._generate_guid(),
            keep_guid=self.keep_guid and self.source_guid is not None,
            date=start.date(),
            start=start.time(),
            end=end.time(),
        )

    @staticmethod
    def fit_windows(
        shifts: Iterable["Shift"],
        windows: Iterable[tuple[datetime, datetime]],
    ) -> list["Shift"]:
        """Clip shifts to the first overlapping window in `windows`."""
        windows = list(windows)
        fitted = []
        for shift in shifts:
            for opening, closing in windows:
                start = max(shift.ts_start, opening)
                end = min(shift.ts_end, closing)
                if start >= end:
                    continue

                fitted.append(shift.moved(start, end))
                break
        return fitted

    @staticmethod
    def fit_schedule(
        shifts: Iterable["Shift"],
        schedules: Iterable[Schedule | ScheduleXML],
        start_offset: timedelta,
        end_offset: timedelta,
    ) -> list["Shift"]:
        """Clip shifts to the combined daily programme windows of schedules (expanded by offsets)."""
        return Shift.fit_windows(shifts, Shift._programme_hours(schedules, start_offset, end_offset))

    @staticmethod
    def _programme_hours(
        schedules: Iterable[Schedule | ScheduleXML],
        start_offset: timedelta,
        end_offset: timedelta,
    ) -> list[tuple[datetime, datetime]]:
        hours: dict[date, tuple[datetime, datetime]] = {}
        for schedule in schedules:
            for day, first, last in schedule.daily_bounds():
                if day in hours:
                    opening, closing = hours[day]
                    first = min(first, opening)
                    last = max(last, closing)
                hours[day] = first, last

        return sorted((first + start_offset, last + end_offset) for first, last in hours.values())
