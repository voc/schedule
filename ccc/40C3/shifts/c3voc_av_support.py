from datetime import time, timedelta

from shifts.filters import EventFilter
from shifts.plans import BlockShiftPlan

from ..edition import Congress40C3
from . import Rooms


class C3VocAvSupport(BlockShiftPlan):
    """Staggered A/B rotation A/V support shifts in the C3VOC office fitted to programme bounds, extending late nights."""

    identifier = "VOC A/V Support"
    congress = Congress40C3
    rooms = [Rooms.B7_B71_VOC]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Clip blocks to 1 hour before the first event and 1 hour after the last event of each day,
    # extending both rotations' final shifts when a late talk pushes the closing bound past 02:30.
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
    extend_last = True

    # Excluded pre-programme intros (other do_not_record shows still use hall A/V and are kept).
    filters = (
        EventFilter.bounds("847358c2-6979-5a68-8a76-cb1bfee71ba7"),  # ignore: Day 2 Modify #3950: Junghacker:innentag Einführung
        EventFilter.bounds("2d1144c0-72fb-5c76-9711-604ea6650e47"),  # ignore: Day 3 Modify #3960: Azubi-Tag Einführung
    )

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
