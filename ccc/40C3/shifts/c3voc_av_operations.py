from datetime import timedelta

from shifts.plans import EntryShiftPlan

from ..congress import Congress40C3


class C3VocAvOperations(EntryShiftPlan):
    """Paired lecture hall A/V operations shifts across all VOC stages."""

    team = "C3VOC"
    name = "A/V Operations"
    congress = Congress40C3
    rooms = Congress40C3.STAGES
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Pair up to 2 consecutive talks with 15 min lead/lag; extend first/last shift of each day by 1 hour.
    merge = 2
    lead = timedelta(minutes=15)
    lag = timedelta(minutes=15)

    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
