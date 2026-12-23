from datetime import timedelta

from shifts.plans import NightShiftPlan

from ..congress import Congress40C3


class SaalLectureHallNightwatch(NightShiftPlan):
    """Overnight lecture hall watch from each hall's last event of a day to its first event next day."""

    team = "🞛 Saal"
    name = "Lecture Hall Nightwatch"
    congress = Congress40C3
    rooms = Congress40C3.STAGES
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)
    length = timedelta(hours=2)
