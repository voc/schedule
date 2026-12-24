from datetime import time

from shifts.plans import BlockShiftPlan

from ..edition import Congress40C3
from . import Stages


class C3VocTeardown(BlockShiftPlan):
    """Day 4 tear-down block shifts, waiting for each stage's last scheduled event to end."""

    identifier = "VOC Tear-down"
    congress = Congress40C3
    rooms = [
        Congress40C3.Crews.B7_B71_VOC,
        Congress40C3.Crews.B7_INFO_VOC,
        *Stages,
    ]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Run tear-down blocks across Day 4; rooms without programme start immediately in the morning.
    fit_to_programme = False
    days = [4]
    blocks = [
        (time(10, 0), time(13, 0)),
        (time(13, 0), time(16, 0)),
        (time(16, 0), time(19, 0)),
        (time(19, 0), time(21, 0)),
        (time(21, 0), time(23, 0)),
        (time(23, 0), time(2, 0)),
    ]

    # Stages wait until their last scheduled event ends before tear-down begins.
    start_after_programme = Stages

    # Offices wait until the latest generated shift of every other plan there ends.
    start_after_latest_shift = [
        Congress40C3.Crews.B7_B71_VOC,
        Congress40C3.Crews.B7_INFO_VOC,
    ]
