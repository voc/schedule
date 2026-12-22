"""Room assignments and VOC stream order for the 40th Chaos Communication Congress."""

from locations.hmc import HMC
from voc import Room


class Rooms:
    """40C3 room identities, including event uses of permanent Hamburg Messe rooms."""

    SAL1_ACCESS = Room(
        name="access",
        stream="access",
        location="A4 – Saal 1",
        capacity=3150,
        guid="1f2ddfbc-7e8c-5af7-b018-ccdac5b7f5c2",
        char="S1",
    )
    SAL2_DISTRIBUTE = Room(
        name="distribute",
        stream="distribute",
        location="B7 – Saal 2",
        capacity=1982,
        guid="b36c394a-f75a-5c20-9f04-790d25d8144e",
        char="S2",
    )
    SAL3_FORK = Room(
        name="fork",
        stream="fork",
        location="B7 – Saal 3",
        capacity=1532,
        guid="fa2ed1b0-f982-59b5-88c5-34f18bfca97d",
        char="S3",
    )
    SAL4_INSPECT = Room(
        name="inspect",
        stream="inspect",
        location="B4 – Saal 4",
        capacity=745,
        guid="ccbea4db-856e-5f8f-9b2a-3876a6614009",
        char="S4",
    )
    SAL5_MODIFY = HMC.Conference.CHICAGO.use(name="modify", stream="modify", char="S5")
    SAL6_SZ = Room(
        name="Sendezentrum Bühne",
        location="B 3/4 Nord",
        capacity=70,
        guid="5c5eabea-d2b4-515a-8df6-d10b05f70b88",
        char="S6",
    )
    SOS_WS_SHANG = HMC.Conference.SHANGHAI.use(
        name="SoS Shanghai",
        capacity=58,
        char="SOSSH",
    )
    SOS_WS_PETER = HMC.Conference.ST_PETERSBURG.use(
        name="SoS Petersburg",
        capacity=58,
        char="SOSSP",
    )
    SOS_LH_PRAG = HMC.Conference.PRAG.use(
        name="SoS Prag",
        capacity=84,
        char="SOSPR",
    )
    SOS_WS_A1A = Room(
        name="SoS Workshop A1.a",
        location=HMC.A1["EG"],
        capacity=48,
        guid="51ca6c4d-f56a-4927-b25c-d5da5ace6f63",
        char="SOSA1A",
    )
    SOS_LH_A1B = Room(
        name="SoS Lecture A1.b",
        location=HMC.A1["EG"],
        capacity=98,
        guid="51ca6c4d-f56a-4927-b25c-d5da5ace6f64",
        char="SOSA1B",
    )
    ASM_WS_HAECK = Room(
        name="Haecksen WS",
        location="B 1/2 Süd",
        capacity=70,
        guid="8155fde6-0d1f-53a5-aa3d-e9d10211891e",
        char="WSHAE",
    )
    ASM_WS_JUGND = Room(
        name="Jugend hackt",
        location="B 1/2 Nord",
        capacity=30,
        guid="367f3779-d736-5839-a795-a2b0096c6210",
        char="WSJH",
    )
    ASM_WS_HHA = Room(
        name="Hardware Hacking Area",
        guid="6a12cdf1-81c9-5220-9ffb-2d249403c5df",
        char="WSHHA",
    )
    ASM_LH_SPAET = Room(
        name="Späti x Komona",
        guid="82590838-31c9-4dd4-bf3b-35a01aea09a9",
        char="SPAE",
    )
    SPAETI = ASM_LH_SPAET
    ASM_LH_KIDS = Room(
        name="Kidspace",
        guid="43825e1d-a798-5f6e-b5e0-bb84e6c92dab",
        char="SKS",
    )
    ASM_WS_KIDS = Room(
        name="Kidspace Workshop",
        guid="b02d5d2b-7a62-5458-aa9d-a105aa6084c9",
        char="WS_KS",
    )
    ASM_WS_BITS = Room(
        name="Bits & Bäume Workshop",
        guid="994f95df-2e99-51c9-840e-282ac981f999",
        char="BB",
    )
    ASM_WS_WIKI = Room(
        name="Wikipaka-Workshopraum",
        guid="ed65a8b8-23e7-5671-a442-2503998b0cc4",
        char="WP",
    )

    CRW_A1_FOC = Room(
        location=HMC.A1["EG"],
        name="Backoffice Merch (FOC)",
        guid="47a657d1-62eb-5eba-acab-8b9cba8d8056",
        char="FOC",
    )
    FOC = CRW_A1_FOC

    CRW_B7_INFO_VOC = Room(
        name="B7 Information",
        location=HMC.B7["EG"],
        description="C3VOC",
        guid="134ee00b-6351-5bbe-a1f2-978c9105ee01",
        char="VOC",
    )
    CRW_B7_B71_VOC = HMC.Meeting.B7_1.use(
        description="C3VOC",
        guid="29b38e1a-96ba-58ba-bb33-f3da257f8c8a",
        char="VOC1",
    )
    E = Room(
        name="Everywhere",
        guid="7abcfbfd-4b2f-4fc4-8e6c-6ff854d4936f",
        char="∀",
    )

    CRW_A4_PRSZ = HMC.Office.PRESSEZENTRUM.use(
        name="A4 Pressezentrum",
        description="Speaker’s Desk, Heralde, Mentalists, Stagemanagement",
        guid="fa5bce41-77d3-570d-92ab-a04230aee93c",
        char="PRSZ",
    )


# Room mapping for 40C3, see https://c3voc.de/wiki/events:40c3:start#raum-mapping
class Stages:
    """Main lecture halls and stages with VOC stream assignments."""

    ACCESS = Rooms.SAL1_ACCESS.use(stream="s1", location=HMC.A4["EG"], capacity=2992)
    DISTRIBUTE = Rooms.SAL2_DISTRIBUTE.use(stream="s2", location=HMC.B7["EG"], capacity=2000)
    FORK = Rooms.SAL3_FORK.use(stream="s3", location=HMC.B7["EG"], capacity=1500)
    INSPECT = Rooms.SAL4_INSPECT.use(stream="s4", location=HMC.B4["OG"])
    MODIFY = Rooms.SAL5_MODIFY.use(stream="s5")
    SZB = Rooms.SAL6_SZ.use(stream="s6", location=HMC.B4["OG"])


# Lecture halls/stages, in VOC stream order s1..s6.
STAGES = [
    Stages.ACCESS,
    Stages.DISTRIBUTE,
    Stages.FORK,
    Stages.INSPECT,
    Stages.MODIFY,
    Stages.SZB,
]


class SoS:
    """Self-organized session rooms for 40C3."""

    SHANGHAI = Rooms.SOS_WS_SHANG
    PETERSBURG = Rooms.SOS_WS_PETER
    PRAG = Rooms.SOS_LH_PRAG
    A1a = Rooms.SOS_WS_A1A
    A1b = Rooms.SOS_LH_A1B


SOS = [
    SoS.SHANGHAI,
    SoS.PETERSBURG,
    SoS.PRAG,
    SoS.A1a,
    SoS.A1b,
]

__all__ = ["SOS", "STAGES", "Rooms", "SoS", "Stages"]
