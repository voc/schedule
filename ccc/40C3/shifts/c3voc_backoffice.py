from datetime import time, timedelta

from shifts.plans import BlockShiftPlan

from ..edition import Congress40C3


class C3VocBackoffice(BlockShiftPlan):
    """C3VOC Backoffice Shifts."""

    team = "C3VOC"
    name = "Backoffice"
    congress = Congress40C3
    rooms = [Congress40C3.Crews.B7_B71_VOC]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Clip blocks to the daily programme bounds.
    start_offset = timedelta(hours=0)
    end_offset = timedelta(hours=0)

    blocks = [
        (time(10, 0), time(13, 0)),
        (time(13, 0), time(16, 0)),
        (time(16, 0), time(19, 0)),
        (time(19, 0), time(22, 0)),
        (time(22, 0), time(1, 0)),
    ]
