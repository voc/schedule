"""Eventless physical venue models and site catalogs."""

from dataclasses import dataclass, field

from voc import Location


@dataclass(frozen=True)
class Floor(Location):
    """A single level inside a venue building, usable as Room(location=...)."""

    name: str
    url: str | None = None

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class Building(Location):
    """A physical venue building with floors keyed by level (e.g. 'EG', 'OG')."""

    code: str
    name: str
    url: str | None = None
    floors: dict[str, Floor] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.url is None and "EG" in self.floors:
            object.__setattr__(self, "url", self.floors["EG"].url)

    def __getitem__(self, level: str) -> Floor:
        """Return a floor by level key, e.g. B1['OG'] -> Floor('B1 OG')."""
        return self.floors[level]

    def __str__(self) -> str:
        return self.code


class Venue(Location):
    """Base metadata class for a physical conference venue."""

    name: str = ""
    short_name: str = ""
    timezone: str = "Europe/Berlin"
    latitude: float | None = None
    longitude: float | None = None
    address: str | None = None
    website: str | None = None
    uri: str | None = None


from .cch import CCH  # noqa: E402
from .hmc import HMC  # noqa: E402

__all__ = ["Building", "CCH", "Floor", "HMC", "Venue"]
