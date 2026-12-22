"""40C3 self-organized session (SoS) rooms."""

from locations.hmc import HMC
from voc import Room, RoomCatalog


class SoS(RoomCatalog):
    """Self-organized session rooms for 40C3."""

    SHANGHAI = HMC.Conference.SHANGHAI.use(
        name="SoS Shanghai (A4 Annex, 2F)",
        capacity=58,
        char="SOSSH",
    )
    PETERSBURG = HMC.Conference.ST_PETERSBURG.use(
        name="SoS Petersburg (A4 Annex, 2F)",
        capacity=58,
        char="SOSSP",
    )
    PRAG = HMC.Conference.PRAG.use(
        name="SoS Prag (A4 Annex, 2F)",
        capacity=84,
        char="SOSPR",
    )
    A1a = Room(
        name="SoS Workshop A1.a (A1, GF)",
        location=HMC.A1["EG"],
        capacity=48,
        guid="51ca6c4d-f56a-4927-b25c-d5da5ace6f63",
        char="SOSA1A",
    )
    A1b = Room(
        name="SoS Lecture A1.b (A1, GF)",
        location=HMC.A1["EG"],
        capacity=98,
        guid="51ca6c4d-f56a-4927-b25c-d5da5ace6f64",
        char="SOSA1B",
    )


__all__ = ["SoS"]
