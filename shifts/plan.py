import inspect
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from functools import cached_property
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
from types import ModuleType
from typing import Protocol

from voc import Event, Room, RoomCatalogMeta, Schedule
from voc.schedulexml import ScheduleXML
from voc.tools import gen_uuid, load_schedule, same_room

from .filters import EventFilter, as_filter, normalise_filters
from .shift import Shift


class ScheduleProvider(Protocol):
    def schedule(self) -> Schedule | ScheduleXML:
        ...


type ScheduleSource = str | Path | Schedule | ScheduleXML | ScheduleProvider


class CyclicDependencyError(ValueError):
    """Raised when shift plans form a circular dependency."""


@dataclass(frozen=True)
class _ProgrammeEntry:
    day: date
    start: datetime
    end: datetime
    event: Event
    bounds: bool
    creates_shift: bool
    solo: bool
    separator: bool


class ShiftPlan(ABC):
    """Base class for shift plans generating Shift lists from conference schedules."""

    # Congress class (e.g. Congress40C3) providing event_dates(), day(), day_number(), and DAY_PARTS.
    congress = None

    # Unique <=16-char label used in shift tags and exported schedule titles; defaults to the class name.
    identifier: str | None = None
    _MAX_IDENTIFIER_LENGTH = 16

    # Declarative event filters; see shifts.filters.EventFilter.
    filters: Iterable = ()

    # Other plan variants whose shifts are named and exported as part of this plan.
    parts: tuple[type["ShiftPlan"], ...] = ()

    # Whether an exported plan may validly contain no shifts.
    allow_empty = False

    # Programme boundary offsets: negative shifts start earlier, positive extends end later.
    start_offset = timedelta()
    end_offset = timedelta()

    # Settings a part takes from the plan it belongs to unless it declares its own.
    _SHARED = ("congress", "rooms", "schedules_to_fit")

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
        context: "GenerationContext | None" = None,
    ):
        if self.identifier is not None and not self._valid_identifier(self.identifier):
            raise TypeError(
                f"{type(self).__name__}.identifier must be a printable string of at most {self._MAX_IDENTIFIER_LENGTH} characters"
            )
        if start_offset is not None:
            self.start_offset = start_offset
        if end_offset is not None:
            self.end_offset = end_offset
        self._fit_sources = None if fit_schedules is None else self._sources(fit_schedules)
        # Shared URL/path cache so multiple plans load each remote feed only once.
        self._feeds = feeds
        self._context = context
        self._own_context: GenerationContext | None = None
        self._normalised_filters: tuple[EventFilter, ...] | None = None
        self._room_entries: dict[tuple[str | None, str | None], dict[date, list[Shift]]] = {}
        self._shift_entry_cache: dict[tuple[str | None, str | None], dict[date, list[_ProgrammeEntry]]] = {}

        self.schedule: Schedule | ScheduleXML | None = None
        if source is not None:
            self._load_schedule(source)

    @classmethod
    def _identifier(cls) -> str:
        return cls.__name__ if cls.identifier is None else cls.identifier

    @staticmethod
    def _valid_identifier(identifier: object) -> bool:
        if not isinstance(identifier, str):
            return False
        return all((
            1 <= len(identifier) <= ShiftPlan._MAX_IDENTIFIER_LENGTH,
            identifier == identifier.strip(),
            identifier.isprintable(),
            not any(ch in "#@[]" for ch in identifier),
        ))

    @staticmethod
    def _is_method_like(value) -> bool:
        return any((
            inspect.isfunction(value),
            inspect.ismethoddescriptor(value),
            isinstance(value, (classmethod, staticmethod)),
            callable(value) and not isinstance(value, type),
        ))

    @staticmethod
    def _settings_from(classes: Iterable[type]) -> frozenset[str]:
        settings = set()
        for klass in classes:
            if klass in (object, ABC):
                continue
            for name, value in vars(klass).items():
                if name.startswith("_"):
                    continue
                if isinstance(value, (property, cached_property)):
                    if name in ("rooms", "schedules_to_fit"):
                        settings.add(name)
                elif not ShiftPlan._is_method_like(value):
                    settings.add(name)
        return frozenset(settings)

    @staticmethod
    def _declares(plan: type["ShiftPlan"], name: str) -> bool:
        return any(name in klass.__dict__ for klass in plan.__mro__ if klass not in (ShiftPlan, ABC, object))

    @classmethod
    def _declared_settings(cls) -> frozenset[str]:
        return cls._settings_from(cls.__mro__)

    @property
    @abstractmethod
    def rooms(self) -> list[Room]:
        ...

    @classmethod
    def having(cls, **settings) -> type["ShiftPlan"]:
        """Return an anonymous variant of this plan with the given declarative settings.

        NightShiftPlan.having(length=timedelta(hours=2)) is a nameless NightShiftPlan subclass.
        It is not discovered by load_plans(), so it is only exported as part of a plan's parts.
        """
        unknown = sorted(name for name in settings if name not in cls._declared_settings())
        if unknown:
            raise TypeError(f"{cls.__name__} has no setting {', '.join(unknown)}")
        if "identifier" in settings and settings["identifier"] is not None:
            if not cls._valid_identifier(settings["identifier"]):
                raise TypeError(
                    f"{cls.__name__}.identifier must be a printable string of at most {cls._MAX_IDENTIFIER_LENGTH} characters"
                )
        if "filters" in settings:
            settings["filters"] = normalise_filters(settings["filters"])
        if "parts" in settings:
            parts = settings["parts"]
            if not isinstance(parts, tuple) or not all(isinstance(part, type) and issubclass(part, ShiftPlan) for part in parts):
                raise TypeError(f"{cls.__name__}.parts must be a tuple of ShiftPlan classes")
        return type(cls.__name__, (cls,), {**settings, "_anonymous": True})

    @classmethod
    def filter(cls, *rules, skip=None, separate_groups: bool = False) -> type["ShiftPlan"]:
        """Return an anonymous variant with additional event filters.

        The variant is a new class; the plan this is called on is not changed.
        """
        filters = (
            *normalise_filters(cls.filters),
            *(as_filter(rule, skip, separate_groups) for rule in rules),
        )
        return cls.having(filters=filters)

    @cached_property
    def _part_instances(self) -> list["ShiftPlan"]:
        owner = type(self)
        parts = []
        for plan in owner.parts:
            shared = {
                name: getattr(owner, name)
                for name in self._SHARED
                if not self._declares(plan, name)
            }
            # Named like its owner, so shifts keep the owner's legacy GUID namespace.
            part = type(owner.__name__, (plan,), shared)
            fit_schedules = None if self._declares(plan, "schedules_to_fit") else self._fit_sources
            parts.append(part(fit_schedules=fit_schedules, feeds=self._feeds, context=self._context))
        return parts

    @property
    def _generation_context(self) -> "GenerationContext":
        if self._context is not None:
            return self._context
        if self._own_context is None:
            congress = self._congress()
            self._own_context = GenerationContext(
                ShiftPlan.load_plans(congress._acronym()),
                {} if self._feeds is None else self._feeds,
            )
        return self._own_context

    def _owned(self) -> list[tuple["ShiftPlan", tuple]]:
        """Return this plan's unnamed shifts and those of its parts, each with the plan that made it."""
        owned = [(self, item) for item in self._planned()]
        for part in self._part_instances:
            owned.extend(part._owned())
        return owned

    @property
    def shifts(self) -> list[Shift]:
        owned = self._owned()
        return self._named([item for _, item in owned], owners=[owner for owner, _ in owned])

    def _planned(self) -> list[tuple]:
        """Return the unnamed (day_number, rotation, Shift[, detail]) tuples behind `shifts`.

        Each reusable plan family returns its own shifts followed by super()._planned(). A concrete
        plan inherits one family and declares any additional variants in `parts`, so all of its
        shifts are named with one counter while each part keeps its own settings and filters.
        """
        return []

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
        fitted = [replace(shift, plan=plan) for shift in self._fit(shifts)]
        known: dict[str, Shift] = {}
        for shift in fitted:
            if shift.guid in known:
                raise ValueError(
                    f"{type(self).__name__} has two shifts with the same identity in {shift.location.displayed().name}: "
                    f"{known[shift.guid].ts_start} and {shift.ts_start}"
                )
            known[shift.guid] = shift
        if not fitted and not self.allow_empty:
            raise ValueError(f"{type(self).__name__} has no shifts")
        return fitted

    def _fit_windows(self) -> list[tuple[datetime, datetime]]:
        return sorted(
            (first + self.start_offset, last + self.end_offset)
            for first, last in self._bounds().values()
        )

    def _fit(self, shifts: list[Shift]) -> list[Shift]:
        # Parts fit their own shifts; clipping them again would drop those outside the programme.
        if not self.fit_to_programme or self.parts:
            return shifts
        if not self.fit_schedules:
            return shifts
        return Shift.fit_windows(shifts, self._fit_windows())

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

    def _filter_rules(self) -> tuple[EventFilter, ...]:
        if self._normalised_filters is None:
            self._normalised_filters = normalise_filters(self.filters)
        return self._normalised_filters

    def _programme_entries(self, room: Room | None = None) -> Iterator[_ProgrammeEntry]:
        """Yield deduplicated programme events with their filter classification."""
        rules = self._filter_rules()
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
                    matching = [rule for rule in rules if rule.matches(event)]
                    start, end = event.local_times(zone)
                    yield _ProgrammeEntry(
                        day=day,
                        start=start,
                        end=end,
                        event=event,
                        bounds=not any("bounds" in rule.skip for rule in matching),
                        creates_shift=not any("shifts" in rule.skip for rule in matching),
                        solo=any("merge" in rule.skip for rule in matching),
                        separator=any(rule.separate_groups for rule in matching),
                    )

    def _events(
        self,
        room: Room | None = None,
        *,
        scope: str = "bounds",
    ) -> Iterator[tuple[date, datetime, datetime, Event]]:
        """Yield events in one filter scope with their schedule day and local start/end times."""
        if scope not in ("bounds", "shifts"):
            raise ValueError(f"Unknown event scope: {scope}")
        for entry in self._programme_entries(room):
            included = entry.bounds if scope == "bounds" else entry.creates_shift
            if included:
                yield entry.day, entry.start, entry.end, entry.event

    def _entries(self, room: Room) -> dict[date, list[Shift]]:
        """Return bounds events for a room as Shift objects, grouped by schedule day and sorted by start."""
        key = (room.guid, room.name)
        if key not in self._room_entries:
            days: dict[date, list[Shift]] = {}
            for entry in self._programme_entries(room):
                # Skip events outside this scope and zero-length or >= 24h events.
                if entry.bounds and timedelta() < entry.end - entry.start < timedelta(days=1):
                    shift = Shift.between(
                        entry.start,
                        entry.end,
                        location=room,
                        name=entry.event.get("title"),
                        source_guid=entry.event.get("guid"),
                    )
                    days.setdefault(entry.day, []).append(shift)
            self._room_entries[key] = {day: sorted(days[day], key=lambda entry: entry.ts_start) for day in sorted(days)}
        return self._room_entries[key]

    def _shift_entries(self, room: Room) -> dict[date, list[_ProgrammeEntry]]:
        """Return shift-creating events and declared separators for Entry grouping."""
        key = (room.guid, room.name)
        if key not in self._shift_entry_cache:
            days: dict[date, list[_ProgrammeEntry]] = {}
            for entry in self._programme_entries(room):
                separator = entry.separator and not entry.creates_shift
                if (entry.creates_shift or separator) and timedelta() < entry.end - entry.start < timedelta(days=1):
                    days.setdefault(entry.day, []).append(
                        replace(entry, solo=entry.creates_shift and entry.solo, separator=separator)
                    )
            self._shift_entry_cache[key] = {day: sorted(days[day], key=lambda item: item.start) for day in sorted(days)}
        return self._shift_entry_cache[key]

    def _bounds(self, room: Room | None = None) -> dict[date, tuple[datetime, datetime]]:
        """Return per-day (earliest start, latest end) across bounds events for one room or all rooms."""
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
        # Format: "<detail> [<identifier>#<counter>@<day>.<block>[:<rotation>]]" when detail is present,
        # otherwise "<identifier>#<counter>@<day>.<block>[:<rotation>]".
        track = f":{rotation}" if rotation else ""
        tag = f"{type(self)._identifier()}#{number}@{day}.{block}{track}"
        return f"{detail} [{tag}]" if detail else tag

    def _named(
        self,
        shifts: list[tuple[int | None, str | None, Shift] | tuple[int | None, str | None, Shift, str | None]],
        owners: list["ShiftPlan"] | None = None,
    ) -> list[Shift]:
        """Assign sequential shift names sorted by start time (preserving room order on ties).

        Shifts that already have a name keep it while still consuming their counter slot.
        `owners` optionally names, per shift, the plan whose _block() picks the day-part label.
        """
        order = sorted(range(len(shifts)), key=lambda index: shifts[index][2].ts_start)
        numbers = {index: number for number, index in enumerate(order, 1)}

        named = []
        for index, item in enumerate(shifts):
            day, rotation, shift = item[:3]
            detail = item[3] if len(item) > 3 else None
            owner = owners[index] if owners else self
            name = shift.name or self._shift_name(
                day, owner._block(shift.ts_start, shift.ts_end), rotation, numbers[index], detail=detail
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

    @classmethod
    def _validate_plan(cls, plan: type["ShiftPlan"], event: str) -> None:
        identifier = plan._identifier()
        if not cls._valid_identifier(identifier):
            raise TypeError(
                f"Shift plan {plan.__name__} in {plan.__module__} needs a printable identifier "
                f"of at most {cls._MAX_IDENTIFIER_LENGTH} characters (without leading/trailing spaces or #, @, [, ])"
            )
        local = f"ccc.{event}.shifts"

        def validate_tree(target: type["ShiftPlan"]) -> None:
            if not isinstance(target.parts, tuple) or not all(
                isinstance(part, type) and issubclass(part, ShiftPlan) for part in target.parts
            ):
                raise TypeError(f"Shift plan {target.__name__} in {target.__module__}.parts must be a tuple of ShiftPlan classes")
            normalise_filters(target.filters)
            if getattr(target, "keep_guid", False) and getattr(target, "merge", 1) != 1:
                raise ValueError(
                    f"Shift plan {target.__name__} in {target.__module__} cannot set keep_guid=True with merge={target.merge}"
                )

            allowed = cls._settings_from(k for k in target.__mro__ if not k.__module__.startswith(local))
            for klass in target.__mro__:
                if not klass.__module__.startswith(local):
                    continue
                for name, value in vars(klass).items():
                    if name.startswith("__") or name in ("_abc_impl", "_anonymous"):
                        continue
                    if isinstance(value, (property, cached_property)) or cls._is_method_like(value):
                        raise TypeError(f"Shift plan {klass.__name__} in {klass.__module__} must be fully declarative; remove {name}()")
                    if name not in allowed:
                        raise TypeError(f"Shift plan {klass.__name__} in {klass.__module__} has no setting {name}")
            for part in target.parts:
                validate_tree(part)

        validate_tree(plan)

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

        identifiers = {}
        for plan in plans.values():
            cls._validate_plan(plan, event)
            identifier = plan._identifier()
            if identifier in identifiers:
                other = identifiers[identifier]
                raise ValueError(f"Shift plans {other.__name__} and {plan.__name__} use the same identifier {identifier}")
            identifiers[identifier] = plan
        return plans


class GenerationContext:
    """Memoised generation of the plans in one export run.

    Plans without a declared dependency are generated only when selected.
    A dependency generates just the other plans declaring one of its rooms.
    """

    def __init__(self, plans: dict[str, type[ShiftPlan]], feeds: dict | None = None):
        self.plans = plans
        self.feeds = {} if feeds is None else feeds
        self.warnings: list[str] = []
        self._results: dict[str, list[Shift]] = {}
        self._errors: dict[str, Exception] = {}
        self._generating: set[str] = set()
        self._warned: set[str] = set()

    def shifts(self, name: str) -> list[Shift]:
        if name in self._results:
            return self._results[name]
        if name in self._errors:
            raise self._errors[name]
        if name in self._generating:
            raise CyclicDependencyError(f"Shift plan {name} depends on itself")
        plan_class = self.plans[name]
        self._generating.add(name)
        try:
            result = plan_class(feeds=self.feeds, context=self).fitted_shifts
        except Exception as error:
            self._errors[name] = error
            raise
        finally:
            self._generating.discard(name)
        self._results[name] = result
        return result

    def latest_end(self, room: Room, excluding: str, *, before: datetime | None = None) -> datetime | None:
        ends = []
        for name, plan_class in self.plans.items():
            if name == excluding or not self._uses_room(plan_class, room) or self._waits_for_latest_shift(plan_class, room):
                continue
            try:
                shifts = self.shifts(name)
            except CyclicDependencyError:
                raise
            except Exception as error:
                if name not in self._warned:
                    self.warnings.append(f"Shift plan {name} failed while resolving a dependency: {error}")
                    self._warned.add(name)
                continue
            ends.extend(
                shift.ts_end
                for shift in shifts
                if self._same_target_room(shift.location, room) and (before is None or shift.ts_start < before)
            )
        return max(ends) if ends else None

    @staticmethod
    def _same_target_room(first: Room, second: Room) -> bool:
        shown_first = first.displayed()
        shown_second = second.displayed()
        return same_room(shown_first, shown_second.name, shown_second.guid)

    @classmethod
    def _uses_room(cls, plan_class: type[ShiftPlan], room: Room) -> bool:
        rooms = getattr(plan_class, "rooms", None)
        if not isinstance(rooms, (list, tuple, RoomCatalogMeta)):
            own_match = True
        else:
            own_match = any(cls._same_target_room(candidate, room) for candidate in rooms)
        if own_match:
            return True
        parts = getattr(plan_class, "parts", ())
        if isinstance(parts, tuple):
            for part in parts:
                if isinstance(part, type) and issubclass(part, ShiftPlan):
                    if ShiftPlan._declares(part, "rooms") and cls._uses_room(part, room):
                        return True
        return False

    @classmethod
    def _waits_for_latest_shift(cls, plan_class: type[ShiftPlan], room: Room) -> bool:
        waiting = getattr(plan_class, "start_after_latest_shift", ())
        if isinstance(waiting, (list, tuple, RoomCatalogMeta)) and any(
            cls._same_target_room(busy, room) for busy in waiting
        ):
            return True
        parts = getattr(plan_class, "parts", ())
        if isinstance(parts, tuple):
            for part in parts:
                if isinstance(part, type) and issubclass(part, ShiftPlan) and cls._waits_for_latest_shift(part, room):
                    return True
        return False
