from datetime import timedelta

from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Halls


class Heralds(EntryShiftPlan):
    """Paired herald shifts on the five main stages with 45 min lead and 15 min lag."""

    congress = Congress40C3
    rooms = Halls
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Pair up to 2 consecutive talks with 45 min lead and 15 min lag.
    merge = 2
    lead = timedelta(minutes=45)
    lag = timedelta(minutes=15)
