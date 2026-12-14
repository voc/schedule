from dataclasses import dataclass, field, replace
from typing import ClassVar

from voc import Room, Location

HMC_HALL_INFO_URL = "https://www.hamburg-messe.de/locations/messegelaende/hallenuebersicht/halleninfos-detail/"

# Slug of each hall info page per HMC location id. HMC relaunched its site in December 2026:
# the old /venues/…/halleninfos-detail?tx_hmclocations_hallviewshow[location]=<id> pages now
# redirect to http:// without the hall. Most new slugs end in the id, but not all (A1–A4, B1 EG),
# so they can't be derived. Checked 2026-12-14, all 200.
HMC_HALL_SLUGS = {
    1: "halle-a1",
    2: "halle-a2",
    3: "halle-a3",
    4: "halle-a4",
    5: "halle-b1-eg",
    6: "halle-b1-og-6",
    7: "halle-b2-eg-7",
    8: "halle-b2-og-8",
    9: "halle-b3-eg-9",
    10: "halle-b3-og-10",
    11: "halle-b4-eg-11",
    12: "halle-b4-og-12",
    13: "halle-b5-13",
    14: "halle-b6-14",
    15: "halle-b7-15",
    16: "foyer-ost-eg-16",
    17: "foyer-ost-og-17",
    20: "eingang-mitte-eg-20",
    21: "eingang-mitte-og-21",
}


def hmc_hall_url(location_id: int) -> str | None:
    """Return the Hamburg Messe und Congress hall info page URL for an HMC location id,
    None if no page is known for it."""
    slug = HMC_HALL_SLUGS.get(location_id)
    return HMC_HALL_INFO_URL + slug if slug else None


@dataclass(frozen=True)
class Floor(Location):
    name: str                   # e.g. "B1 EG", usable as Room(location=...)
    hmc_id: int | None = None   # HMC location id of this floor
    c3nav: str | None = None    # c3nav space slug, https://40c3.c3nav.de/l/<slug>/

    @property
    def url(self) -> str | None:
        return hmc_hall_url(self.hmc_id) if self.hmc_id else None

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Building(Location):
    code: str
    name: str
    hmc_id: int | None = None
    floors: dict[str, Floor] = field(default_factory=dict)  # keyed by level, e.g. "EG", "OG"

    @property
    def url(self) -> str | None:
        """HMC page of the building, falling back to its ground floor page."""
        if self.hmc_id:
            return hmc_hall_url(self.hmc_id)
        eg = self.floors.get("EG")
        return eg.url if eg else None

    def __getitem__(self, level: str) -> Floor:
        """B1["OG"] -> Floor("B1 OG")"""
        return self.floors[level]

    def __str__(self):
        return self.code


def floor(hmc_id: int | None = None, c3nav: str | None = None) -> Floor:
    """Floor spec without a name; building() names it "<code> <level>"."""
    return Floor("", hmc_id, c3nav)


def building(code: str, floors: dict[str, Floor], name: str | None = None) -> Building:
    """Building with floors keyed by level, bottom-up, e.g.

    building("A4", {"EG": floor(4, "ha4"), "ZG": floor(), "3.OG": floor()})
    Levels: EG (Erdgeschoss), ZG (Zwischengeschoss), OG, 2.OG, 3.OG, ...
    """
    return Building(code, name or f"Halle {code}", floors={
        level: replace(f, name=f"{code} {level}") for level, f in floors.items()
    })



# https://wiki.cccv.de/general/sites/hmc/start
class MHC(Location):
    Conference: ClassVar[type["Conference"]]
    Meeting: ClassVar[type["Meeting"]]
    Office: ClassVar[type["Office"]]

    name = "Messe Hamburg"
    short_name = "MHC"
    timezone = "Europe/Berlin"
    latitude = 53.5627   # TODO: verify
    longitude = 9.9845   # TODO: verify
    address = "Messeplatz 1, 20357 Hamburg, Germany"
    website = "https://www.hamburg-messe.de/"
    uri = "https://www.hamburg-messe.de/locations/messegelaende/"

    # HMC location ids per floor from the HMC column of https://wiki.cccv.de/events/40c3/raeume/public-raeume
    # c3nav slugs from https://40c3.c3nav.de/api/v2/mapdata/spaces/ (via cad.test.c3voc.de)
    A1 = building("A1", {"EG": floor(1, "ha1"), "ZG": floor()})
    A2 = building("A2", {"EG": floor(2, "ha2"), "ZG": floor()})
    A3 = building("A3", {"EG": floor(3), "ZG": floor()})
    A4 = building("A4", {"EG": floor(4, "ha4"), "ZG": floor(), "2.OG": floor(), "3.OG": floor()})
    B1 = building("B1", {"EG": floor(5, "hb1-0"), "OG": floor(6, "hb1-1")})
    B2 = building("B2", {"EG": floor(7, "hb2-0"), "OG": floor(8, "hb2-1")})
    B3 = building("B3", {"EG": floor(9, "hb3-0"), "ZG": floor(), "OG": floor(10, "hb3-1"), "2.OG": floor()})
    B4 = building("B4", {"EG": floor(11, "hb4-0"), "OG": floor(12, "hb4")})
    B5 = building("B5", {"EG": floor(13, "hb5"), "ZG": floor()})
    B6 = building("B6", {"EG": floor(14)})
    B7 = building("B7", {"EG": floor(15, "hb7"), "ZG": floor()})
    EM = building("EM", {"EG": floor(20), "OG": floor(21)}, name="Eingang Mitte")
    EO = building("EO", {"EG": floor(16), "ZG": floor(), "OG": floor(17), "2.OG": floor()}, name="Eingang Ost")  # c3nav "Foyer Ost" (fe-0) is same as EO

    BUILDINGS = (A1, A2, A3, A4, B1, B2, B3, B4, B5, B6, B7, EM, EO)


# Venue rooms, from the HMC Team/Crew-Räume list; floors follow rooms.json where they differ.
# description: HMC notes, area: m²
class Conference:
    # A4, 2.OG / 3.OG
    CHICAGO = Room(name='Chicago', description='Vortragssaal', area=900, capacity=780, location=MHC.A4['3.OG'], guid='ce637ba3-bf74-5fab-b95f-b92a8b0c4903')

    OSAKA_1 = Room(name='Osaka 1', area=41, location=MHC.A4['2.OG'])
    OSAKA_2 = Room(name='Osaka 2', area=39, location=MHC.A4['2.OG'])
    OSAKA_3 = Room(name='Osaka 3', area=40, location=MHC.A4['2.OG'])
    OSAKA = Room(name='Osaka', description='teilbar', area=123, capacity=120, location=MHC.A4['2.OG'])

    SHANGHAI_1 = Room(name='Shanghai 1', area=31, location=MHC.A4['2.OG'])
    SHANGHAI_2 = Room(name='Shanghai 2', area=33, location=MHC.A4['2.OG'])
    SHANGHAI_3 = Room(name='Shanghai 3', area=36, location=MHC.A4['2.OG'])
    SHANGHAI = Room(name='Shanghai', description='teilbar', area=135, capacity=119, location=MHC.A4['2.OG'])

    ST_PETERSBURG_1 = Room(name='St. Petersburg 1', area=31, location=MHC.A4['2.OG'])
    ST_PETERSBURG_2 = Room(name='St. Petersburg 2', area=33, location=MHC.A4['2.OG'])
    ST_PETERSBURG_3 = Room(name='St. Petersburg 3', area=33, location=MHC.A4['2.OG'])
    ST_PETERSBURG = Room(name='St. Petersburg', description='teilbar', area=132, capacity=116, location=MHC.A4['2.OG'])

    PRAG = Room(name='Prag', area=114, capacity=84, location=MHC.A4['2.OG'])

    # B3, ZG / 2.OG
    KOPENHAGEN_1 = Room(name='Kopenhagen 1', area=95, location=MHC.B3['ZG'])
    KOPENHAGEN_2 = Room(name='Kopenhagen 2', area=94, location=MHC.B3['ZG'])
    KOPENHAGEN_3 = Room(name='Kopenhagen 3', area=158, location=MHC.B3['ZG'])
    KOPENHAGEN_4 = Room(name='Kopenhagen 4', area=54, location=MHC.B3['ZG'])
    KOPENHAGEN = Room(name='Kopenhagen', description='teilbar', area=347, capacity=368, location=MHC.B3['ZG'])

    MARSEILLE_1 = Room(name='Marseille 1', area=89, location=MHC.B3['2.OG'])
    MARSEILLE_2 = Room(name='Marseille 2', area=66, location=MHC.B3['2.OG'])
    MARSEILLE_3 = Room(name='Marseille 3', area=60, location=MHC.B3['2.OG'])
    MARSEILLE = Room(name='Marseille', description='teilbar', area=215, capacity=255, location=MHC.B3['2.OG'])


    # Eingang Ost, OG / 2.OG
    LUEBECK_1 = Room(name='Lübeck 1', description='Glasfront zu Foyer Eingang Ost 1. OG', area=269, location=MHC.EO['OG'])
    LUEBECK_3 = Room(name='Lübeck 3', description='Zugang durch Lübeck 1', area=46, location=MHC.EO['OG'])
    LUEBECK_2 = Room(name='Lübeck 2', description='Teppich, offen zu Foyer Eingang Ost 2. OG, Fenster zum Hof', location=MHC.EO['2.OG'])


class Meeting:
    # A1, ZG (HMC list: floor 1)
    # description='Fenster zu A1'
    A1_1 = Room(name='A1.1', area=26, capacity=24, location=MHC.A1['ZG'])
    A1_1_LAGER = Room(name='A1.1 Lager', description='Zugang durch A1.1', area=10, location=MHC.A1['ZG'])
    A1_2 = Room(name='A1.2', area=15, location=MHC.A1['ZG'])
    A1_3 = Room(name='A1.3',area=30, capacity=28, location=MHC.A1['ZG'])
    A1_4 = Room(name='A1.4', area=30, capacity=28, location=MHC.A1['ZG'])
    GAESTECLUB = Room(name='Gästeclub', description='Garderobe, Lagerraum, Sanitärräume, Bar', area=100, location=MHC.A1['ZG'])

    # A2, ZG (HMC list: floor 1)
    A2_1 = Room(name='A2.1', area=65, capacity=60, location=MHC.A2['ZG'])
    A2_1_LAGER = Room(name='A2.1 Lager', description='Zugang durch A2.1', area=14, location=MHC.A2['ZG'])
    A2_2 = Room(name='A2.2', area=17, location=MHC.A2['ZG'])
    A2_3 = Room(name='A2.3', area=28, location=MHC.A2['ZG'])

    # A4, ZG (HMC list: A2 floor 1; rooms.json: A4 ZG)
    A4_1 = Room(name='A4.1', area=33, capacity=29, location=MHC.A4['ZG'])
    A4_2 = Room(name='A4.2', area=75, capacity=84, location=MHC.A4['ZG'])
    A4_3 = Room(name='A4.3', area=85, capacity=78, location=MHC.A4['ZG'])

    # B5, ZG (HMC list: floor 1)
    # B5.1: HMC list says "gibt es nicht?", rooms.json has it
    B5_1 = Room(name='B5.1', location=MHC.B5['ZG'])
    B5_2 = Room(name='B5.2', area=26, capacity=25, location=MHC.B5['ZG'])
    B5_3 = Room(name='B5.3', area=21, capacity=20, location=MHC.B5['ZG'])
    B5_4 = Room(name='B5.4', area=44, capacity=45, location=MHC.B5['ZG'])

    # B7, ZG (HMC list: floor 1)
    B7_1 = Room(name='B7.1', area=87, capacity=98, location=MHC.B7['ZG'])

class Office:
    # Eingang Mitte
    EM_PRESSEAKKREDITIERUNG = Room(name='Presseakkreditierung', description='Infocounter, 48 Pressefächer, 104 Schließfächer', location=MHC.EM['EG'])
    EM_PLB_1 = Room(name='Projektleitungsbüro 1', description='Counter davor', area=15, location=MHC.EM['OG'])
    EM_PLB_2 = Room(name='Projektleitungsbüro 2', description='Counter davor', area=14, location=MHC.EM['OG'])
    EM_PLB_3 = Room(name='Projektleitungsbüro 3', description='Counter davor', area=24, location=MHC.EM['OG'])
    EM_BUSINESS_CENTER = Room(name='Business Center (Eingang Mitte)', area=26, location=MHC.EM['OG'])
    EM_BESPRECHUNGSRAUM = Room(name='Besprechungsraum (Eingang Mitte)', area=26, location=MHC.EM['OG'])
    PRESSECLUB = Room(name='Presseclub', description='an der Halle A4, Garderobe, Küche, Tresen, Empfangscounter', area=230, location=MHC.A4['2.OG'])

    # Eingang Ost aka Foyer Ost
    EO_PLB_C4 = Room(name='Projektleitungsbüro C4', description='Counter davor, Fenster zum Hof, neben ELA-Zentrale', area=10, location=MHC.EO['EG'])
    EO_PLB_C5 = Room(name='Projektleitungsbüro C5', description='Counter davor, Fenster nach Hof', area=10, location=MHC.EO['EG'])
    EO_PLB_C6 = Room(name='Projektleitungsbüro C6', description='Counter davor, Fenster zum Hof', area=10, location=MHC.EO['EG'])
    EO_PLB_C7 = Room(name='Projektleitungsbüro C7', description='Counter davor', area=10, location=MHC.EO['EG'])
    EO_BUSINESS_CENTER = Room(name='Business Center (Eingang Ost)', description='Glasfront zum Foyer Eingang Ost', area=11, location=MHC.EO['EG'])
    EO_GEBETSRAUM = Room(name='Gebetsraum', description='Waschgelegenheit', location=MHC.EO['EG'])

MHC.Conference = Conference
MHC.Meeting = Meeting
MHC.Office = Office