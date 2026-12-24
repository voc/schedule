"""Declarative event filters for schedule-based shift plans."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from voc import Event

FilterMatch = str | Mapping[str, Any] | Callable[[Event], bool]

_SCOPES = frozenset({"bounds", "shifts", "join"})


@dataclass(frozen=True)
class EventFilter:
    """One exclusion rule and the computations it applies to.

    A string matches an event GUID, a mapping matches event fields, and a
    callable receives the event itself. The ``shifts`` scope prevents a direct
    shift, ``bounds`` removes the event from programme bounds and clipping,
    and ``join`` gives an Entry event a shift of its own.
    """

    match: FilterMatch
    scopes: frozenset[str] = frozenset({"shifts"})
    separate_groups: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.scopes, str):
            raise TypeError("Filter scopes must be a collection of scope names, not a string")
        scopes = frozenset(self.scopes)
        if not scopes or not scopes <= _SCOPES:
            raise ValueError(f"Unknown filter scopes: {', '.join(sorted(scopes - _SCOPES))}")
        if self.separate_groups and "shifts" not in scopes:
            raise ValueError("separate_groups requires the 'shifts' scope")
        if not isinstance(self.match, (str, Mapping)) and not callable(self.match):
            raise TypeError("A filter must match by GUID, event fields, or a callable")
        object.__setattr__(self, "scopes", scopes)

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


def as_filter(value, scopes=None, separate_groups=False) -> EventFilter:
    """Return `value` as an EventFilter, overriding its scopes when given."""
    if isinstance(value, EventFilter):
        return EventFilter(
            value.match,
            value.scopes if scopes is None else frozenset(scopes),
            value.separate_groups or separate_groups,
        )
    return EventFilter(value, frozenset({"shifts"}) if scopes is None else frozenset(scopes), separate_groups)


def normalise_filters(values: Iterable) -> tuple[EventFilter, ...]:
    """Normalise the filter declarations stored on a plan class."""
    if isinstance(values, (str, Mapping)) or callable(values):
        raise TypeError("filters must be a sequence of filter declarations")
    return tuple(as_filter(value) for value in values)


__all__ = ["EventFilter", "as_filter", "normalise_filters"]
