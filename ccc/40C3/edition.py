"""40C3 edition configuration, schedule sources, and venue assignments."""

from functools import cached_property

from locations.hmc import HMC
from voc import GenericConference, PretalxConference

from ..base import Congress
from .rooms import Assemblies, Crews, Halls, Rooms, SoS, Stages, Workshop


class Congress40C3(Congress):
    """40th Chaos Communication Congress (2026, Hamburg Messe)."""

    NUMBER = 40
    ACRONYM = "40C3"
    YEAR = 2026
    VENUE = HMC

    Rooms = Rooms
    Halls = Halls
    Stages = Stages
    SoS = SoS
    Workshop = Workshop
    Assemblies = Assemblies
    Crews = Crews

    @cached_property
    def music(self) -> PretalxConference:
        """Chaos Computer Music Club Pretalx source (lazily initialized on first access)."""
        return self._pretalx(f"{self.acronym}-chaos-computer-music-club", "music")

    @cached_property
    def punk(self) -> PretalxConference:
        """Call for Punk Pretalx source (lazily initialized on first access)."""
        return self._pretalx(f"{self.acronym}-call-for-punk", "punk")

    @cached_property
    def subconferences(self) -> list[GenericConference]:
        """Subconference sources merged alongside the main schedule."""
        return [self.music, self.punk]


__all__ = ["Congress40C3"]
