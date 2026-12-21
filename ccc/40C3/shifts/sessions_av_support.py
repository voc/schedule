from datetime import timedelta

from shifts.plans import ProgrammeShiftPlan

from ..congress import Congress40C3


class SessionsAvSupport(ProgrammeShiftPlan):
    """Floating 2-hour A/V support shifts covering self-organized sessions across the hub programme."""

    team = "Sessions"
    name = "A/V Support"
    congress = Congress40C3
    rooms = [Congress40C3.Rooms.E]
    # Hub schedule covers self-organized sessions across all rooms, not just VOC stages.
    schedules_to_fit = (Congress40C3.HUB_SCHEDULE,)

    # Share overall daily programme bounds across all rooms ("Everywhere").
    per_room = False
    length = timedelta(hours=2)
