from datetime import time, timedelta

from shifts.plans import HoursShiftPlan

from ..congress import Congress40C3


class ShocOffice(HoursShiftPlan):
    """Overlapping 2-hour SHOC office shifts in the A4 press centre on Days 1–4."""

    team = "SHOC"
    name = "Office"
    congress = Congress40C3
    # Located in the A4 press centre.
    rooms = [Congress40C3.Rooms.CRW_A4_PRSZ]

    # Programme days 1–4 with 2h shifts overlapping by 1h for handover.
    hours = {
        1: (time(10, 0), time(23, 0)),
        2: (time(10, 0), time(23, 0)),
        3: (time(10, 0), time(23, 0)),
        4: (time(10, 0), time(15, 0)),
    }
    length = timedelta(hours=2)
    overlap = timedelta(hours=1)
