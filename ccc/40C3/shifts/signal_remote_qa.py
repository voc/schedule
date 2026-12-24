from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class SignalRemoteQa(EntryShiftPlan):
    """One shift per talk across all VOC stages for remote Q&A moderation."""

    identifier = "Remote Q&A"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)
