from datetime import time, timedelta

from shifts.plans import NightShiftPlan, UntilProgrammeShiftPlan

from ..edition import Congress40C3
from . import Rooms


class SaalLectureHallNightwatch(NightShiftPlan):
    """Overnight lecture hall watch: the night before Day 1 and every night between programme days."""

    identifier = "🞛 Saal - LH.NW"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)
    length = timedelta(hours=2)

    # From 23:00 on Day -1 through Day 0 to each hall's first event of Day 1.
    parts = (
        UntilProgrammeShiftPlan.having(
            starts={-1: time(23)},
            cover_days=(0,),
            length=timedelta(hours=2),
        ),
    )
