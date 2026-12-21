from datetime import timedelta

from shifts.plans import BreakFocusedShiftPlan

from ..congress import Congress40C3


class HacCrowdConsulting(BreakFocusedShiftPlan):
    """Break-focused crowd consulting shifts for the three largest lecture halls."""

    team = "HAC"
    name = "Crowd Consulting"
    congress = Congress40C3
    rooms = [
        Congress40C3.Stages.ACCESS,
        Congress40C3.Stages.DISTRIBUTE,
        Congress40C3.Stages.FORK,
    ]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Cover each hall from 1 hour before its first event until 1 hour after its last event.
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)

    # 2h target shifts on 15-minute boundaries, flexible within 1h30–2h30 to avoid handovers during pauses.
    length = timedelta(hours=2)
    shortest = timedelta(hours=1, minutes=30)
    longest = timedelta(hours=2, minutes=30)
