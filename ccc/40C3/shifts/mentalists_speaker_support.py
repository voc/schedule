from datetime import time, timedelta

from shifts.plans import HoursShiftPlan

from ..congress import Congress40C3


class MentalistsSpeakerSupport(HoursShiftPlan):
    """Fixed-hour speaker support shifts in the A4 press centre from Day 0 through Day 4."""

    team = "Mentalists"
    name = "Speaker Support"
    congress = Congress40C3
    rooms = [Congress40C3.Rooms.CRW_A4_PRSZ]

    # Speaker support hours from Day 0 (pre-congress) through Day 4.
    hours = {
        0: (time(10, 0), time(23, 0)),
        1: (time(10, 0), time(20, 0)),
        2: (time(10, 0), time(20, 0)),
        3: (time(10, 0), time(20, 0)),
        4: (time(10, 0), time(13, 0)),
    }
    length = timedelta(hours=2)
