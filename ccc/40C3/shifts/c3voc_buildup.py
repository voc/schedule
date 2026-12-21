from datetime import time

from shifts.plans import BlockShiftPlan

from ..congress import Congress40C3


class C3VocBuildup(BlockShiftPlan):
    """Pre-congress build-up block shifts on Day -1 and Day 0 across VOC offices and stages."""

    team = "C3VOC"
    name = "Build-up"
    congress = Congress40C3
    rooms = [
        Congress40C3.Rooms.CRW_B7_B71_VOC,
        Congress40C3.Rooms.CRW_B7_INFO_VOC,
        *Congress40C3.STAGES,
    ]

    # Two build-up days prior to Day 1 (Day -1 and Day 0).
    days = [-1, 0]
    blocks = [
        (time(10, 0), time(13, 0)),
        (time(13, 0), time(16, 0)),
        (time(16, 0), time(19, 0)),
        (time(19, 0), time(21, 0)),
        (time(21, 0), time(23, 0)),
        (time(23, 0), time(2, 0)),
    ]
