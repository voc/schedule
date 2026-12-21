"""Hamburg Messe buildings, floors and permanent rooms."""

from dataclasses import dataclass, field, replace
from typing import ClassVar

from voc import Location, Room

HMC_HALL_INFO_URL = "https://www.hamburg-messe.de/locations/messegelaende/hallenuebersicht/halleninfos-detail/"

# Slug of each hall info page per HMC location id. HMC relaunched its site in December 2026:
# the old /venues/.../halleninfos-detail?tx_hmclocations_hallviewshow[location]=<id> pages now
# redirect to http:// without the hall. Most new slugs end in the id, but not all (A1-A4, B1 EG),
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
    or None if no page is known for it."""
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
class HMC(Location):
    Conference: ClassVar[type["Conference"]]
    Meeting: ClassVar[type["Meeting"]]
    Office: ClassVar[type["Office"]]

    name = "Hamburg Messe"
    short_name = "HMC"
    timezone = "Europe/Berlin"
    latitude = 53.563233
    longitude = 9.976250
    address = "Messeplatz 1 / Karolinenstraße, 20357 Hamburg"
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
    CHICAGO = Room(name='Chicago', description='Vortragssaal', area=900, capacity=780, location=HMC.A4['3.OG'], guid='ce637ba3-bf74-5fab-b95f-b92a8b0c4903')

    OSAKA_1 = Room(name='Osaka 1', area=41, location=HMC.A4['2.OG'], guid='98a5d080-8c7b-504a-b145-38656739397d')
    OSAKA_2 = Room(name='Osaka 2', area=39, location=HMC.A4['2.OG'], guid='de620ba2-639b-5c5d-937d-4892f2e97678')
    OSAKA_3 = Room(name='Osaka 3', area=40, location=HMC.A4['2.OG'], guid='a73ef2b9-6656-533a-a59c-6d1b6bf5dc68')
    OSAKA = Room(name='Osaka', description='teilbar', area=123, capacity=120, location=HMC.A4['2.OG'], guid='4b514928-ae8d-5e3e-92ea-9de66982e0d0')

    SHANGHAI_1 = Room(name='Shanghai 1', area=31, location=HMC.A4['2.OG'], guid='dc235415-3494-5323-8a65-f9f7673fda98')
    SHANGHAI_2 = Room(name='Shanghai 2', area=33, location=HMC.A4['2.OG'], guid='5040bec5-bfc8-51ae-9051-1156fc921e6a')
    SHANGHAI_3 = Room(name='Shanghai 3', area=36, location=HMC.A4['2.OG'], guid='e0b556f0-fd98-5caf-952c-ab33fdbf64cc')
    SHANGHAI = Room(name='Shanghai', description='teilbar', area=135, capacity=119, location=HMC.A4['2.OG'], guid='d1837f95-b02b-572b-89a7-7c486fbf7b94')

    ST_PETERSBURG_1 = Room(name='St. Petersburg 1', area=31, location=HMC.A4['2.OG'], guid='85409a5b-e681-5242-a336-5e00df198148')
    ST_PETERSBURG_2 = Room(name='St. Petersburg 2', area=33, location=HMC.A4['2.OG'], guid='607da6ca-9f18-5aae-92a9-3ed3adbf52bd')
    ST_PETERSBURG_3 = Room(name='St. Petersburg 3', area=33, location=HMC.A4['2.OG'], guid='815d9bb6-15b2-54e9-9c7b-f9231e23dc76')
    ST_PETERSBURG = Room(name='St. Petersburg', description='teilbar', area=132, capacity=116, location=HMC.A4['2.OG'], guid='8393b698-f290-5064-9c6b-479618581e0f')

    PRAG = Room(name='Prag', area=114, capacity=84, location=HMC.A4['2.OG'], guid='ebf78e86-6a6b-504b-a3ab-b33c864b47fa')

    # B3, ZG / 2.OG
    KOPENHAGEN_1 = Room(name='Kopenhagen 1', area=95, location=HMC.B3['ZG'], guid='9f893e43-bcee-5007-b041-6fa0d83eaa34')
    KOPENHAGEN_2 = Room(name='Kopenhagen 2', area=94, location=HMC.B3['ZG'], guid='cbd8c3ff-b6f0-5e07-af87-dca7a0bf6d3e')
    KOPENHAGEN_3 = Room(name='Kopenhagen 3', area=158, location=HMC.B3['ZG'], guid='7cc4133a-f395-59dd-b96a-7b03752c19da')
    KOPENHAGEN_4 = Room(name='Kopenhagen 4', area=54, location=HMC.B3['ZG'], guid='e95105ae-de28-5c11-8d9d-3b2b6f6cd2e2')
    KOPENHAGEN = Room(name='Kopenhagen', description='teilbar', area=347, capacity=368, location=HMC.B3['ZG'], guid='d089b79a-1134-5664-8c21-4333d066edb3')

    MARSEILLE_1 = Room(name='Marseille 1', area=89, location=HMC.B3['2.OG'], guid='52028e09-e189-5fd5-b643-ec2dede906eb')
    MARSEILLE_2 = Room(name='Marseille 2', area=66, location=HMC.B3['2.OG'], guid='7e078c96-f502-5bf1-bc17-64ae6ae13d40')
    MARSEILLE_3 = Room(name='Marseille 3', area=60, location=HMC.B3['2.OG'], guid='d4309c15-96cd-5b91-b5b3-0892686e73be')
    MARSEILLE = Room(name='Marseille', description='teilbar', area=215, capacity=255, location=HMC.B3['2.OG'], guid='6e9b4622-2056-57e2-839e-9a481fc3792f')
    MARSEILLE_2_3 = MARSEILLE_2 + MARSEILLE_3  # combined rooms get a guid derived from their parts

    # Eingang Ost, OG / 2.OG
    LUEBECK_1 = Room(name='Lübeck 1', description='Glasfront zu Foyer Eingang Ost 1. OG', area=269, location=HMC.EO['OG'], guid='e97d90ed-5204-5360-9747-3dd496c03963')
    LUEBECK_3 = Room(name='Lübeck 3', description='Zugang durch Lübeck 1', area=46, location=HMC.EO['OG'], guid='5f2e6fae-defd-502f-80e2-1cc67833c160')
    LUEBECK_2 = Room(name='Lübeck 2', description='Teppich, offen zu Foyer Eingang Ost 2. OG, Fenster zum Hof', location=HMC.EO['2.OG'], guid='b561364f-9092-5380-ae5a-08118b0bf3f7')


class Meeting:
    # A1, ZG (HMC list: floor 1)
    # description='Fenster zu A1'
    A1_1 = Room(name='A1.1', area=26, capacity=24, location=HMC.A1['ZG'], guid='c2a40aab-27b9-51eb-9d14-bccd1226624f')
    A1_1_LAGER = Room(name='A1.1 Lager', description='Zugang durch A1.1', area=10, location=HMC.A1['ZG'], guid='de29f960-2729-597b-82de-9d6fdf45493d')
    A1_2 = Room(name='A1.2', area=15, location=HMC.A1['ZG'], guid='5c4500d6-0ace-5eda-8f05-8cc44e72f4e1')
    A1_3 = Room(name='A1.3', area=30, capacity=28, location=HMC.A1['ZG'], guid='40fef558-85b2-5c04-952c-0859ed7e8b83')
    A1_4 = Room(name='A1.4', area=30, capacity=28, location=HMC.A1['ZG'], guid='68ae42de-9f7c-5021-9b1a-3d3317cf5eb9')
    GAESTECLUB = Room(name='Gästeclub', description='Garderobe, Lagerraum, Sanitärräume, Bar', area=100, location=HMC.A1['ZG'], guid='b8002941-2761-54d5-91a7-fb252be9abca')

    # A2, ZG (HMC list: floor 1)
    A2_1 = Room(name='A2.1', area=65, capacity=60, location=HMC.A2['ZG'], guid='dfaf6a7f-5db7-5d83-83d8-5b931f2a2391')
    A2_1_LAGER = Room(name='A2.1 Lager', description='Zugang durch A2.1', area=14, location=HMC.A2['ZG'], guid='b7b07b31-2302-51e5-a92c-cb963273b67d')
    A2_2 = Room(name='A2.2', area=17, location=HMC.A2['ZG'], guid='e3157631-6a8e-55b2-b4d9-b3b06cc20f14')
    A2_3 = Room(name='A2.3', area=28, location=HMC.A2['ZG'], guid='8cb2c1b1-0518-510c-a360-5da95b931d1a')

    # A4, ZG (HMC list: A2 floor 1; rooms.json: A4 ZG)
    A4_1 = Room(name='A4.1', area=33, capacity=29, location=HMC.A4['ZG'], guid='675ab57c-18d6-5e57-9768-b03c03978b3d')
    A4_2 = Room(name='A4.2', area=75, capacity=84, location=HMC.A4['ZG'], guid='f120cc5c-7167-5c57-a8de-013d306b6949')
    A4_3 = Room(name='A4.3', area=85, capacity=78, location=HMC.A4['ZG'], guid='f24d0800-c1f9-5676-848e-21b383285089')

    # B5, ZG (HMC list: floor 1)
    # B5.1: HMC list says "gibt es nicht?", rooms.json has it
    B5_1 = Room(name='B5.1', location=HMC.B5['ZG'], guid='b8ba9df4-072e-58b4-8a3e-237907d89510')
    B5_2 = Room(name='B5.2', area=26, capacity=25, location=HMC.B5['ZG'], guid='47e76e6b-8ff2-5f95-a6c4-70ab05fecc6f')
    B5_3 = Room(name='B5.3', area=21, capacity=20, location=HMC.B5['ZG'], guid='44aab2bf-c28d-5537-80b2-46ad45c5ae2f')
    B5_4 = Room(name='B5.4', area=44, capacity=45, location=HMC.B5['ZG'], guid='68d6f4d6-7696-5972-9250-2b0e796cf450')

    # B7, ZG (HMC list: floor 1)
    B7_1 = Room(name='B7.1', area=87, capacity=98, location=HMC.B7['ZG'], guid='29b38e1a-96ba-58ba-bb33-f3da257f8c8a')


class Office:
    # Eingang Mitte
    EM_PRESSEAKKREDITIERUNG = Room(name='Presseakkreditierung', description='Infocounter, 48 Pressefächer, 104 Schließfächer', location=HMC.EM['EG'], guid='a95ffbc6-f1cc-5ebc-9122-cb5ee170a31d')
    EM_PLB_1 = Room(name='Projektleitungsbüro 1', description='Counter davor', area=15, location=HMC.EM['OG'], guid='44d96fb8-182d-5800-9a60-b0107e577228')
    EM_PLB_2 = Room(name='Projektleitungsbüro 2', description='Counter davor', area=14, location=HMC.EM['OG'], guid='8e1e9813-a77e-54e7-8b19-8624ad986bd4')
    EM_PLB_3 = Room(name='Projektleitungsbüro 3', description='Counter davor', area=24, location=HMC.EM['OG'], guid='8043cb9d-e4f8-5568-956e-c436482b7caf')
    EM_PLB_4 = Room(name='Projektleitungsbüro 4', location=HMC.EM['OG'], guid='8148c48d-1374-59f0-af53-80fd803a1452')
    EM_PLB_5 = Room(name='Projektleitungsbüro 5', location=HMC.EM['OG'], guid='bec861a1-72ff-5063-b192-2c6bdc693b9d')
    EM_BUSINESS_CENTER = Room(name='Business Center (Eingang Mitte)', area=26, location=HMC.EM['OG'], guid='1156cff1-8200-5533-b140-28c2afa728e8')
    EM_BESPRECHUNGSRAUM = Room(name='Besprechungsraum (Eingang Mitte)', area=26, location=HMC.EM['OG'], guid='494ec950-05ba-506f-9a3d-f322b0200b66')
    PRESSECLUB = Room(name='Presseclub', description='an der Halle A4, Garderobe, Küche, Tresen, Empfangscounter', area=230, location=HMC.A4['2.OG'], guid='2c39617d-2a48-5e12-9600-94e7d5ba17a6')
    # not in the HMC list; place and equipment from the press pages of the HMC fairs INTERNORGA and WindEnergy, no area given
    PRESSEZENTRUM = Room(name='Pressezentrum', description='Eingang Mitte, 2. OG, Presse Lounge mit Arbeitsplätzen, Schließfächer, Garderobe', location=HMC.A4['2.OG'], guid='dfab1fb6-db03-569e-ae76-709abc979026')

    # Eingang Ost aka Foyer Ost
    EO_PLB_C4 = Room(name='Projektleitungsbüro C4', description='Counter davor, Fenster zum Hof, neben ELA-Zentrale', area=10, location=HMC.EO['EG'], guid='4a924e23-84c8-5314-84ce-962e9534e852')
    EO_PLB_C5 = Room(name='Projektleitungsbüro C5', description='Counter davor, Fenster nach Hof', area=10, location=HMC.EO['EG'], guid='9b8c4403-741a-5a9a-aa08-c040823057f4')
    EO_PLB_C6 = Room(name='Projektleitungsbüro C6', description='Counter davor, Fenster zum Hof', area=10, location=HMC.EO['EG'], guid='1eeb1935-bbcd-504f-a49f-d54027ff99be')
    EO_PLB_C7 = Room(name='Projektleitungsbüro C7', description='Counter davor', area=10, location=HMC.EO['EG'], guid='c38a3885-47af-5bbd-b555-6b0323e18d0c')
    EO_BESPRECHUNGSRAUM_FO_ZG = Room(name='Besprechungsraum FO ZG', location=HMC.EO['ZG'], guid='bc2381b8-a555-5a55-b0ba-78dd30422948')
    EO_BUSINESS_CENTER = Room(name='Business Center (Eingang Ost)', description='Glasfront zum Foyer Eingang Ost', area=11, location=HMC.EO['EG'], guid='49e1c44e-6476-54c8-b5db-8aa3208fec80')
    EO_GEBETSRAUM = Room(name='Gebetsraum', description='Waschgelegenheit', location=HMC.EO['EG'], guid='524357fd-5b2b-5ad1-9ddd-f50f0eb6e9ee')


HMC.Conference = Conference
HMC.Meeting = Meeting
HMC.Office = Office
