from datetime import time, timedelta

from shifts.plans import BlockShiftPlan

from ..congress import Congress40C3


class C3VocAvSupport(BlockShiftPlan):
    """Staggered A/B rotation A/V support shifts in the C3VOC office clipped to programme bounds."""

    team = "C3VOC"
    name = "A/V Support"
    congress = Congress40C3
    rooms = [Congress40C3.Rooms.CRW_B7_B71_VOC]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Clip blocks to 1 hour before the first event and 1 hour after the last event of each day.
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)

    # Staggered A/B rotations running from morning through post-midnight.
    blocks = {
        "A": [
            (time(10, 0), time(12, 0)),
            (time(12, 0), time(15, 0)),
            (time(15, 0), time(18, 0)),
            (time(18, 0), time(21, 0)),
            (time(21, 0), time(0, 0)),
            (time(0, 0), time(2, 0)),
        ],
        "B": [
            (time(10, 30), time(13, 30)),
            (time(13, 30), time(16, 30)),
            (time(16, 30), time(19, 30)),
            (time(19, 30), time(22, 30)),
            (time(22, 30), time(1, 30)),
            (time(1, 30), time(2, 30)),
        ],
    }
