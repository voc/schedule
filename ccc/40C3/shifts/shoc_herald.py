from datetime import timedelta

from shifts.plans import EntryShiftPlan

from ..congress import Congress40C3


class ShocHerald(EntryShiftPlan):
    """Paired herald shifts on the five main stages with 45 min lead and 15 min lag."""

    team = "SHOC"
    subteam = "Heralds"
    name = "Herald"
    congress = Congress40C3
    rooms = [
        Congress40C3.Stages.ACCESS,
        Congress40C3.Stages.DISTRIBUTE,
        Congress40C3.Stages.FORK,
        Congress40C3.Stages.INSPECT,
        Congress40C3.Stages.MODIFY,
    ]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Pair up to 2 consecutive talks with 45 min lead and 15 min lag.
    merge = 2
    lead = timedelta(minutes=45)
    lag = timedelta(minutes=15)
