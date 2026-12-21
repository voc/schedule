"""40C3 schedule sources and venue assignments."""

from locations.hmc import HMC

from ..congress import Congress
from .rooms import SOS, STAGES, Rooms, SoS, Stages


class Congress40C3(Congress):
    """40th Chaos Communication Congress (2026, Hamburg Messe)."""

    NUMBER = 40
    ACRONYM = "40C3"
    YEAR = 2026
    VENUE = HMC

    Rooms = Rooms
    Stages = Stages
    SoS = SoS
    STAGES = STAGES
    SOS = SOS


__all__ = ["Congress40C3"]
