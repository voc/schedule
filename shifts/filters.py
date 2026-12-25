"""Declarative event filters for schedule-based shift plans."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from voc import Event

FilterMatch = str | Mapping[str, Any] | Callable[[Event], bool]

_SKIP_TARGETS = frozenset({"bounds", "shifts", "merge"})


def _is_truthy_flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        return value.strip().casefold() in ("true", "1", "yes")
    return False


def _is_recording_optout(event: Event) -> bool:
    if _is_truthy_flag(event.get("do_not_record")):
        return True
    if _is_truthy_flag(event.get("recording/optout")):
        return True
    recording = event.get("recording")
    if isinstance(recording, Mapping) and _is_truthy_flag(recording.get("optout")):
        return True
    flags = event.get("flags")
    if isinstance(flags, (list, tuple, set, frozenset)) and "DO_NOT_RECORD" in flags:
        return True
    return False


@dataclass(frozen=True)
class EventFilter:
    """One exclusion rule and which computations skip matching events.

    A string matches an event GUID, a mapping matches event fields, and a
    callable receives the event itself. ``skip`` names one target or a collection
    of targets: ``"shifts"`` prevents creating a direct shift, ``"bounds"``
    excludes the event from programme bounds and clipping, and ``"merge"`` gives
    an Entry event a shift of its own instead of merging it with neighbours.
    """

    match: FilterMatch
    skip: str | Iterable[str] = frozenset({"shifts"})
    separate_groups: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.skip, str):
            targets = frozenset({self.skip})
        elif isinstance(self.skip, Iterable):
            targets = frozenset(self.skip)
        else:
            raise TypeError("Filter skip must be a target name or collection of target names")
        if not targets:
            raise ValueError("Filter skip must not be empty")
        if not all(isinstance(target, str) for target in targets):
            raise TypeError("Filter skip targets must be strings")
        if not targets <= _SKIP_TARGETS:
            raise ValueError(f"Unknown filter skip targets: {', '.join(sorted(targets - _SKIP_TARGETS))}")
        if self.separate_groups and "shifts" not in targets:
            raise ValueError("separate_groups requires skipping 'shifts'")
        if not isinstance(self.match, (str, Mapping)) and not callable(self.match):
            raise TypeError("A filter must match by GUID, event fields, or a callable")
        object.__setattr__(self, "skip", targets)

    @classmethod
    def solo(cls, match: FilterMatch) -> "EventFilter":
        """Give matching Entry events a shift of their own (skip merging with neighbours)."""
        return cls(match, skip="merge")

    @classmethod
    def bounds(cls, match: FilterMatch) -> "EventFilter":
        """Exclude matching events from daily programme bounds and clipping."""
        return cls(match, skip="bounds")

    @classmethod
    def exclude(cls, match: FilterMatch, *, separate_groups: bool = False) -> "EventFilter":
        """Exclude matching events from creating shifts."""
        return cls(match, skip="shifts", separate_groups=separate_groups)

    @classmethod
    def do_not_record(cls, *, skip: str | Iterable[str] = "shifts", separate_groups: bool = False) -> "EventFilter":
        """Exclude recording opt-out events across schedule.json (v1/v2) and schedule.xml feeds."""
        return cls(_is_recording_optout, skip=skip, separate_groups=separate_groups)

    def matches(self, event: Event) -> bool:
        if isinstance(self.match, str):
            return event.get("guid") == self.match
        if isinstance(self.match, Mapping):
            return all(self._matches_field(event.get(field), expected) for field, expected in self.match.items())
        return bool(self.match(event))

    @staticmethod
    def _matches_field(value: Any, expected: Any) -> bool:
        if callable(expected):
            return bool(expected(value))
        if isinstance(expected, (set, frozenset, tuple)):
            try:
                return value in expected
            except TypeError:
                return any(value == item for item in expected)
        if isinstance(expected, list):
            return value == expected if isinstance(value, list) else value in expected
        return value == expected


def as_filter(value, skip=None, separate_groups: bool = False) -> EventFilter:
    """Return `value` as an EventFilter, overriding its skip targets when given."""
    if isinstance(value, EventFilter):
        return EventFilter(
            value.match,
            value.skip if skip is None else skip,
            value.separate_groups or separate_groups,
        )
    return EventFilter(value, "shifts" if skip is None else skip, separate_groups)


def normalise_filters(values: Iterable) -> tuple[EventFilter, ...]:
    """Normalise the filter declarations stored on a plan class."""
    if isinstance(values, (str, Mapping)) or callable(values):
        raise TypeError("filters must be a sequence of filter declarations")
    return tuple(as_filter(value) for value in values)


__all__ = ["EventFilter", "as_filter", "normalise_filters"]
