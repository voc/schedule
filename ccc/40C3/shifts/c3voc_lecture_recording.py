from shifts.plans import EntryShiftPlan
from voc import Event

from ..edition import Congress40C3


class C3VocLectureRecording(EntryShiftPlan):
    """One shift per recordable talk on VOC stages, skipping recording opt-outs."""

    team = "C3VOC"
    name = "Lecture Recording"
    congress = Congress40C3
    rooms = Congress40C3.Stages
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    def includes(self, event: Event) -> bool:
        # Skip recording opt-outs (JSON: do_not_record, XML: recording/optout).
        return not event.get("do_not_record") and event.get("recording/optout") not in ("true", "1")
