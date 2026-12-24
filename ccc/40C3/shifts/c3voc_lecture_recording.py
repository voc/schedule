from shifts.filters import EventFilter
from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class C3VocLectureRecording(EntryShiftPlan):
    """One shift per recordable talk on VOC stages, skipping recording opt-outs."""

    identifier = "Stream Recording"
    congress = Congress40C3
    rooms = Rooms.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Skip recording opt-outs (JSON: do_not_record, XML: recording/optout).
    filters = (
        EventFilter({"do_not_record": lambda value: bool(value)}),
        EventFilter({"recording/optout": ("true", "1")}),
    )
