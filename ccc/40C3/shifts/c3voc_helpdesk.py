from datetime import timedelta

from shifts.plans import ProgrammeShiftPlan

from ..edition import Congress40C3


class C3VocHelpdesk(ProgrammeShiftPlan):
    """3-hour C3VOC helpdesk shifts in C3VOC Helpdesk (B7 Information) spanning 1 hour before to 1 hour after the daily programme."""

    team = "C3VOC"
    name = "Helpdesk"
    congress = Congress40C3
    rooms = [Congress40C3.Crews.B7_INFO_VOC]
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # Share overall daily programme bounds across VOC stages since C3VOC Helpdesk (B7 Information) has no talks of its own.
    per_room = False
    start_offset = timedelta(hours=-1)
    end_offset = timedelta(hours=1)
    length = timedelta(hours=3)
