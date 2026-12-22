"""40C3 assembly workshop rooms."""

from locations.hmc import HMC
from voc import Room, RoomCatalog


class Workshop(RoomCatalog):
    """Workshop rooms hosted by assemblies at 40C3."""

    HAECKSEN = Room(
        name="Haecksen WS (B1/B2 Annex South, GF)",
        location="B 1/2 Süd",
        capacity=70,
        guid="8155fde6-0d1f-53a5-aa3d-e9d10211891e",
        char="WSHAE",
    )
    JUGEND_HACKT = Room(
        name="Jugend hackt (B1/B2 Annex North, 1F)",
        location="B 1/2 Nord",
        capacity=30,
        guid="367f3779-d736-5839-a795-a2b0096c6210",
        char="WSJH",
    )
    HHA = Room(
        name="Hardware Hacking Area (B2, GF)",
        location=HMC.B2["EG"],
        guid="6a12cdf1-81c9-5220-9ffb-2d249403c5df",
        char="WSHHA",
    )
    KIDSPACE_WS = Room(
        name="Kidspace Workshop (B1, GF)",
        location=HMC.B1["EG"],
        guid="b02d5d2b-7a62-5458-aa9d-a105aa6084c9",
        char="WS_KS",
    )
    BITS = Room(
        name="Bits & Bäume Workshop (A1, GF)",
        location=HMC.A1["EG"],
        guid="994f95df-2e99-51c9-840e-282ac981f999",
        char="BB",
    )
    WIKIPAKA = Room(
        name="Wikipaka-Workshopraum",
        guid="ed65a8b8-23e7-5671-a442-2503998b0cc4",
        char="WP",
    )


__all__ = ["Workshop"]
