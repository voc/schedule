from datetime import timedelta

from shifts.filters import EventFilter
from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class SignalRemoteQa(EntryShiftPlan):
    """One shift per recordable talk across all VOC stages (+15 min lead/lag) for remote Q&A moderation."""

    identifier = "Remote Q&A"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    lead = timedelta(minutes=15)
    lag = timedelta(minutes=15)
    keep_guid = True

    # Only run remote Q&A when recording/streaming is enabled (do_not_record is false).
    filters = (EventFilter.do_not_record(),)
