from datetime import timedelta

from shifts.plans import ProgrammeShiftPlan

from ..congress import Congress40C3


class ShocStagemanagement(ProgrammeShiftPlan):
    """Per-stage 4-hour stagemanagement shifts spanning 1 hour before to 1 hour after each hall's programme."""

    team = "SHOC"
    subteam = "Stagemanagers"
    name = "Stagemanagement"
    congress = Congress40C3
    rooms = [
        Congress40C3.Stages.ACCESS,
        Congress40C3.Stages.DISTRIBUTE,
        Congress40C3.Stages.FORK,
        Congress40C3.Stages.INSPECT,
        Congress40C3.Stages.MODIFY,
    ]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Cover each stage from 1 hour before its first event until 1 hour after its last event.
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
    length = timedelta(hours=4)
    # Merge trailing remainder into the previous shift only when shorter than 1 hour.
    rest = timedelta(hours=1)
