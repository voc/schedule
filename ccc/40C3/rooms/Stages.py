"""40C3 main lecture halls and stages in VOC stream order (s1..s6)."""

from locations.hmc import HMC
from voc import Room, RoomCatalog


# Room mapping for 40C3, see https://c3voc.de/wiki/events:40c3:start#raum-mapping
class Halls(RoomCatalog):
    """Main 40C3 lecture halls with VOC stream assignments (s1..s5)."""

    ACCESS = Room(
        name="access",
        stream="s1",
        location=HMC.A4["EG"],
        capacity=2992,
        guid="1f2ddfbc-7e8c-5af7-b018-ccdac5b7f5c2",
        char="S1",
    )
    DISTRIBUTE = Room(
        name="distribute",
        stream="s2",
        location=HMC.B7["EG"],
        capacity=2000,
        guid="b36c394a-f75a-5c20-9f04-790d25d8144e",
        char="S2",
    )
    FORK = Room(
        name="fork",
        stream="s3",
        location=HMC.B7["EG"],
        capacity=1500,
        guid="fa2ed1b0-f982-59b5-88c5-34f18bfca97d",
        char="S3",
    )
    INSPECT = Room(
        name="inspect",
        stream="s4",
        location=HMC.B4["OG"],
        capacity=745,
        guid="ccbea4db-856e-5f8f-9b2a-3876a6614009",
        char="S4",
    )
    MODIFY = HMC.Conference.CHICAGO.use(name="modify", stream="s5", char="S5")


class Stages(Halls):
    """Main lecture halls and stages with VOC stream assignments (s1..s6)."""

    SZB = Room(
        name="Sendezentrum Bühne",
        stream="s6",
        location=HMC.B4["OG"],
        capacity=70,
        guid="5c5eabea-d2b4-515a-8df6-d10b05f70b88",
        char="S6",
    )


__all__ = ["Halls", "Stages"]
