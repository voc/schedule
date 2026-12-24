from datetime import timedelta

from shifts.plans import ProgrammeShiftPlan

from ..edition import Congress40C3
from . import Rooms


class Stagemanagement(ProgrammeShiftPlan):
    """Per-stage 4-hour stagemanagement shifts spanning 1 hour before to 1 hour after each hall's programme."""

    identifier = "Stage Mgmt"
    congress = Congress40C3
    rooms = Rooms.Halls
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Cover each stage from 1 hour before its first event until 1 hour after its last event.
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
    length = timedelta(hours=4)
    # Merge trailing remainder into the previous shift only when shorter than 1 hour.
    rest = timedelta(hours=1)
