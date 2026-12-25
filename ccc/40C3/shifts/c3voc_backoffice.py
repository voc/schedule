from datetime import timedelta

from shifts.filters import EventFilter
from shifts.plans import ProgrammeShiftPlan

from ..edition import Congress40C3
from . import Rooms


class C3VocBackoffice(ProgrammeShiftPlan):
    """3-hour C3VOC backoffice shifts in C3VOC Office (B7, 1F) spanning 1h before to 1h after the daily programme."""

    identifier = "VOC Office"
    congress = Congress40C3
    rooms = [Rooms.B7_B71_VOC]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Share overall daily programme bounds across VOC stages since C3VOC Office has no talks of its own.
    per_room = False
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
    length = timedelta(hours=3)
    # Add a new trailing shift whenever at least 1 hour remains past the last 3-hour boundary.
    rest = timedelta(hours=1)

    # Excluded pre-programme intros so backoffice opens at 10:00 (1h before the 11:00 main programme).
    filters = (
        EventFilter.bounds("847358c2-6979-5a68-8a76-cb1bfee71ba7"),  # ignore: Day 2 Modify #3950: Junghacker:innentag Einführung
        EventFilter.bounds("2d1144c0-72fb-5c76-9711-604ea6650e47"),  # ignore: Day 3 Modify #3960: Azubi-Tag Einführung
    )
