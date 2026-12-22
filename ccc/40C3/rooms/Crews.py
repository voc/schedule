"""40C3 crew, backoffice, and operational rooms."""

from locations.hmc import HMC
from voc import Room, RoomCatalog


class Crews(RoomCatalog):
    """Crew offices, service desks, and virtual operational rooms at 40C3."""

    FOC = Room(
        location=HMC.A1["EG"],
        name="Backoffice Merch (A1, GF)",
        description="FOC",
        guid="47a657d1-62eb-5eba-acab-8b9cba8d8056",
        char="FOC",
    )
    B7_INFO_VOC = Room(
        name="C3VOC Helpdesk (B7 Information)",
        location=HMC.B7["EG"],
        description="C3VOC",
        guid="134ee00b-6351-5bbe-a1f2-978c9105ee01",
        char="VOC",
    )
    B7_B71_VOC = HMC.Meeting.B7_1.use(
        name="C3VOC Office (B7.1)",
        description="C3VOC",
        guid="29b38e1a-96ba-58ba-bb33-f3da257f8c8a",
        char="VOC1",
    )
    A4_PRSZ = HMC.Office.PRESSEZENTRUM.use(
        name="Speakers' Desk (A4 Annex, 2F)",
        description="Speaker’s Desk, Heralde, Mentalists, Stagemanagement",
        guid="fa5bce41-77d3-570d-92ab-a04230aee93c",
        char="PRSZ",
    )
    E = Room(
        name="Everywhere",
        guid="7abcfbfd-4b2f-4fc4-8e6c-6ff854d4936f",
        char="∀",
    )


__all__ = ["Crews"]
