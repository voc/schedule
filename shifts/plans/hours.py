from datetime import date, datetime, time, timedelta

from voc import Room

from .window import WindowShiftPlan


class HoursShiftPlan(WindowShiftPlan):
    """Covers explicit clock-time windows on configured congress days, independent of the programme."""

    # Clock-planned shifts derive their GUIDs from date/start/end rather than slot indices.
    floating = False

    # Mapping of congress day number -> (start_time, end_time). end <= start rolls past midnight.
    hours: dict[int, tuple[time, time]] = {}

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        congress = self._congress()
        windows = []
        for number, (start, end) in sorted(self.hours.items()):
            day = congress.day(number)
            closing = datetime.combine(day, end)
            if end <= start:
                closing += timedelta(days=1)
            windows.append((day, datetime.combine(day, start), closing))
        return windows
