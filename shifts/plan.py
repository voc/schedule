import inspect
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime, timedelta
from functools import cached_property
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
from types import ModuleType
from typing import Protocol

from voc import Event, Room, RoomCatalogMeta, Schedule
from voc.schedulexml import ScheduleXML
from voc.tools import gen_uuid, load_schedule

from .shift import Shift


class ScheduleProvider(Protocol):
    def schedule(self) -> Schedule | ScheduleXML:
        ...


type ScheduleSource = str | Path | Schedule | ScheduleXML | ScheduleProvider


class ShiftPlan(ABC):
    """Base class for shift plans generating Shift lists from conference schedules."""

    # Congress class (e.g. Congress40C3) providing event_dates(), day(), day_number(), and DAY_PARTS.
    congress = None

    # Optional team prefix used in shift titles (e.g. "Heralds").
    team: str | None = None

    # Programme boundary offsets: negative shifts start earlier, positive extends end later.
    start_offset = timedelta()
    end_offset = timedelta()

    # Whether fitted_shifts clips shifts to the daily bounds of fit_schedules.
    # Programme-driven plan subclasses disable this because they derive shifts directly from events.
    fit_to_programme = True

    def __init__(
        self,
        source: ScheduleSource | None = None,
        *,
        fit_schedules: Iterable[ScheduleSource] | None = None,
        start_offset: timedelta | None = None,
        end_offset: timedelta | None = None,
        feeds: dict[str, Schedule | ScheduleXML | BaseException] | None = None,
    ):
        if start_offset is not None:
            self.start_offset = start_offset
        if end_offset is not None:
            self.end_offset = end_offset
        self._fit_sources = None if fit_schedules is None else self._sources(fit_schedules)
        # Shared URL/path cache so multiple plans load each remote feed only once.
        self._feeds = feeds
        self._room_entries: dict[tuple[str | None, str | None], dict[date, list[Shift]]] = {}

        self.schedule: Schedule | ScheduleXML | None = None
        if source is not None:
            self._load_schedule(source)

    @property
    def name(self) -> str:
        return type(self).__name__

    @property
    def title(self) -> str:
        """Full display title combining optional team and plan name (deduplicated when equal)."""
        if self.team and self.name and self.team.casefold() == self.name.casefold():
            return self.team
        return " ".join(filter(None, (self.team, self.name)))

    @property
    @abstractmethod
    def rooms(self) -> list[Room]:
        ...

    @property
    @abstractmethod
    def shifts(self) -> list[Shift]:
        ...

    @property
    def schedules_to_fit(self) -> Iterable[ScheduleSource]:
        return ()

    @cached_property
    def fit_schedules(self) -> list[Schedule | ScheduleXML]:
        # An explicit empty list disables fitting without fetching default feeds.
        sources = self._sources(self.schedules_to_fit) if self._fit_sources is None else self._fit_sources
        return [self._schedule_from(source, self._feeds) for source in sources]

    @property
    def fitted_shifts(self) -> list[Shift]:
        shifts = self.shifts
        if not isinstance(shifts, list):
            raise TypeError(f"{type(self).__name__}.shifts must be a property that returns a list of shifts")
        plan = type(self).__name__
        return [replace(shift, plan=plan) for shift in self._fit(shifts)]

    def _fit(self, shifts: list[Shift]) -> list[Shift]:
        if not self.fit_to_programme:
            return shifts
        schedules = self.fit_schedules
        if not schedules:
            return shifts
        return Shift.fit_schedule(shifts, schedules, self.start_offset, self.end_offset)

    def _load_schedule(self, source: ScheduleSource) -> Schedule | ScheduleXML:
        self.schedule = self._schedule_from(source)
        return self.schedule

    @staticmethod
    def _sources(sources: Iterable[ScheduleSource]) -> tuple[ScheduleSource, ...]:
        # Guard against passing a single URL, Path, or Schedule (all are iterable).
        if isinstance(sources, (str, Path, Schedule, ScheduleXML)):
            raise TypeError("Fit schedules must be a list of sources, not a single source")
        return tuple(sources)

    @staticmethod
    def _schedule_from(
        source: ScheduleSource,
        feeds: dict[str, Schedule | ScheduleXML | BaseException] | None = None,
    ) -> Schedule | ScheduleXML:
        if isinstance(source, (str, Path)):
            if feeds is None:
                return load_schedule(source)
            key = str(source)
            if key not in feeds:
                try:
                    feeds[key] = load_schedule(source)
                except Exception as exc:
                    feeds[key] = exc
            cached = feeds[key]
            if isinstance(cached, BaseException):
                raise cached
            schedule = cached
        elif isinstance(source, (Schedule, ScheduleXML)):
            schedule = source
        else:
            schedule = source.schedule()
            if not isinstance(schedule, (Schedule, ScheduleXML)):
                raise TypeError("Schedule provider must return a Schedule or ScheduleXML")

        # Return a deep copy so plans can mutate events without affecting shared feeds.
        return deepcopy(schedule)

    def _rooms(self) -> list[Room]:
        rooms = self.rooms
        if not isinstance(rooms, (list, tuple, RoomCatalogMeta)):
            raise TypeError(f"{type(self).__name__}.rooms must be a list of rooms")
        return rooms

    def _programme(self) -> list[Schedule | ScheduleXML]:
        schedules = self.fit_schedules
        if not schedules and self._fit_sources is None:
            raise TypeError(f"{type(self).__name__} follows the programme and needs schedules_to_fit")
        return schedules

    def _congress(self):
        if self.congress is None:
            raise TypeError(f"{type(self).__name__} needs its congress, for example congress = Congress40C3")
        return self.congress

    def includes(self, event: Event) -> bool:
        """Filter predicate for schedule events read by _events()/_entries()/_bounds().

        Override in subclasses to exclude events (e.g. do_not_record). Does not affect
        programme window clipping when fit_to_programme is enabled.
        """
        return True

    def _events(self, room: Room | None = None) -> Iterator[tuple[date, datetime, datetime, Event]]:
        """Yield included events across fit_schedules with their schedule day and local start/end times.

        Deduplicates events by GUID across feeds so an event present in both the hub
        schedule and a sub-conference feed is only yielded once.
        """
        seen_guids: set[str] = set()
        for schedule in self._programme():
            zone = schedule.conference_zone()
            for day, events in schedule.daily_events(room):
                for event in events:
                    guid = event.get("guid")
                    if guid:
                        if guid in seen_guids:
                            continue
                        seen_guids.add(guid)
                    if self.includes(event):
                        start, end = event.local_times(zone)
                        yield day, start, end, event

    def _entries(self, room: Room) -> dict[date, list[Shift]]:
        """Return included events for a room as Shift objects, grouped by schedule day and sorted by start."""
        key = (room.guid, room.name)
        if key not in self._room_entries:
            days: dict[date, list[Shift]] = {}
            for day, start, end, event in self._events(room):
                # Skip zero-length or >= 24h events.
                if timedelta() < end - start < timedelta(days=1):
                    entry = Shift.between(start, end, location=room, name=event.get("title"), source_guid=event.get("guid"))
                    days.setdefault(day, []).append(entry)
            self._room_entries[key] = {day: sorted(days[day], key=lambda entry: entry.ts_start) for day in sorted(days)}
        return self._room_entries[key]

    def _bounds(self, room: Room | None = None) -> dict[date, tuple[datetime, datetime]]:
        """Return per-day (earliest start, latest end) across included events for one room or all rooms."""
        bounds: dict[date, tuple[datetime, datetime]] = {}
        for day, start, end, _ in self._events(room):
            first, last = bounds.get(day, (start, end))
            bounds[day] = min(first, start), max(last, end)
        return dict(sorted(bounds.items()))

    def _shift(self, start: datetime, end: datetime, room: Room, **fields) -> Shift:
        return Shift.between(start, end, location=room, plan=type(self).__name__, **fields)

    def _shift_name(
        self,
        day: int,
        block: str,
        rotation: str | None,
        number: int,
        detail: str | None = None,
    ) -> str:
        # Format: "[<detail> ](<plan>/<day>/<block>[:<rotation>]#<counter>)"
        # e.g. "Opening + card10 (Heralds/1/Morning#1)" or "(C3VocAvSupport/1/Morning:B#2)".
        track = f":{rotation}" if rotation else ""
        tag = f"({type(self).__name__}/{day}/{block}{track}#{number})"
        return f"{detail} {tag}" if detail else tag

    def _named(
        self,
        shifts: list[tuple[int | None, str | None, Shift] | tuple[int | None, str | None, Shift, str | None]],
    ) -> list[Shift]:
        """Assign sequential shift names sorted by start time (preserving room order on ties).

        Shifts that already have a name keep it while still consuming their counter slot.
        """
        order = sorted(range(len(shifts)), key=lambda index: shifts[index][2].ts_start)
        numbers = {index: number for number, index in enumerate(order, 1)}

        named = []
        for index, item in enumerate(shifts):
            day, rotation, shift = item[:3]
            detail = item[3] if len(item) > 3 else None
            name = shift.name or self._shift_name(
                day, self._block(shift.ts_start, shift.ts_end), rotation, numbers[index], detail=detail
            )
            named.append(replace(shift, name=name))
        return named

    def _block(self, start: datetime, end: datetime) -> str:
        """Return the congress DAY_PARTS label covering most of [start, end)."""
        return self._congress().day_part(start.time(), end.time())

    @staticmethod
    def _slot_guid(room: Room, day: date, slot: int) -> str:
        """Stable GUID for a positional shift slot on a room/day so shifts keep IDs if times move."""
        return gen_uuid(f"shift:{day}:{slot}:{room.guid or gen_uuid(room.name)}")

    def _shift_from_event(self, event: Event, location: Room, *, append_generator: bool = False) -> Shift:
        zone = self.schedule.conference_zone() if self.schedule is not None else None
        start, end = event.local_times(zone)
        generator = None
        if append_generator:
            if self.schedule is None:
                raise ValueError("Load a schedule before requesting its generator")
            generator = self.schedule.generator_name()
        return Shift(
            date=start.date(),
            start=start.time(),
            end=end.time(),
            location=location,
            source_guid=event.get("guid"),
            generator=generator,
        )

    @staticmethod
    def _plan_modules(event: str) -> Iterator[ModuleType]:
        # Event acronyms such as 40C3 start with a digit and require dynamic import.
        package = import_module(f"ccc.{event}.shifts")
        yield package
        for module in iter_modules(package.__path__, prefix=f"{package.__name__}."):
            yield import_module(module.name)

    @classmethod
    def load_plans(cls, event: str) -> dict[str, type["ShiftPlan"]]:
        """Discover all concrete ShiftPlan subclasses under ccc.<event>.shifts, keyed by class name."""
        plans = {}
        abstract = []
        for module in cls._plan_modules(event):
            for name, plan in inspect.getmembers(module, inspect.isclass):
                # Ignore imported classes and aliases so each plan is registered once.
                if plan.__module__ != module.__name__ or name != plan.__name__:
                    continue
                if not issubclass(plan, cls):
                    continue
                if inspect.isabstract(plan):
                    if hasattr(plan, "_generate_shifts"):
                        raise TypeError(f"Shift plan {name} in {module.__name__} defines _generate_shifts(), use the shifts property")
                    abstract.append(plan)
                    continue
                if name in plans:
                    other_module = plans[name].__module__
                    raise ValueError(f"Shift plan {name} defined in both {other_module} and {module.__name__}")
                plans[name] = plan

        # Reject abstract leaf classes that are not subclassed by any other plan in the package.
        for plan in abstract:
            if not any(issubclass(other, plan) for other in [*plans.values(), *abstract] if other is not plan):
                missing = ", ".join(sorted(plan.__abstractmethods__))
                raise TypeError(f"Shift plan {plan.__name__} in {plan.__module__} does not implement {missing}")
        return plans
