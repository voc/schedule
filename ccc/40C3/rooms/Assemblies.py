"""40C3 assembly stages and lecture spaces."""

from locations.hmc import HMC
from voc import Room, RoomCatalog


class Assemblies(RoomCatalog):
    """Assembly lecture and stage rooms at 40C3."""

    SPAETI = Room(
        name="Späti x Komona (B3, GF)",
        location=HMC.B3["EG"],
        guid="82590838-31c9-4dd4-bf3b-35a01aea09a9",
        char="SPAE",
    )
    KIDSPACE = Room(
        name="Kidspace (B1, GF)",
        location=HMC.B1["EG"],
        guid="43825e1d-a798-5f6e-b5e0-bb84e6c92dab",
        char="SKS",
    )


__all__ = ["Assemblies"]
