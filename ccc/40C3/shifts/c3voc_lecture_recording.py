from datetime import timedelta

from shifts.filters import EventFilter
from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class C3VocLectureRecording(EntryShiftPlan):
    """One shift per recordable talk on VOC stages (+15 min lead/lag), skipping recording opt-outs."""

    identifier = "Stream Recording"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    lead = timedelta(minutes=15)
    lag = timedelta(minutes=15)

    # Skip recording opt-outs (JSON: do_not_record / flags, XML: recording/optout).
    filters = (EventFilter.do_not_record(),)
