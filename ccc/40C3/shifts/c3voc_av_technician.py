from datetime import timedelta

from shifts.filters import EventFilter
from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class C3VocAvTechnician(EntryShiftPlan):
    """Paired lecture hall A/V technician shifts across all VOC stages."""

    identifier = "VOC A/V Tech"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Pair up to 2 consecutive talks with 15 min lead/lag; extend first/last shift of each day by 1 hour.
    merge = 2
    lead = timedelta(minutes=15)
    lag = timedelta(minutes=15)

    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)

    # Excluded pre-programme intros (other do_not_record events still need hall A/V technicians).
    filters = (
        EventFilter("847358c2-6979-5a68-8a76-cb1bfee71ba7"),  # ignore: Day 2 Modify #3950: Junghacker:innentag Einführung
        EventFilter("2d1144c0-72fb-5c76-9711-604ea6650e47"),  # ignore: Day 3 Modify #3960: Azubi-Tag Einführung
    )
