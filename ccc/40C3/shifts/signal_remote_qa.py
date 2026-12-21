from shifts.plans import EntryShiftPlan

from ..congress import Congress40C3


class SignalRemoteQa(EntryShiftPlan):
    """One shift per talk across all VOC stages for remote Q&A moderation."""

    team = "Signal"
    name = "Remote Q&A"
    congress = Congress40C3
    rooms = Congress40C3.STAGES
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE, Congress40C3.SENDEZENTRUM_SCHEDULE)

    # One shift per talk keeping original titles (including recording opt-outs).
    entry_titles = True
