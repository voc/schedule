from datetime import date, datetime, time, timedelta

from voc import Room

from .window import WindowShiftPlan


class HoursShiftPlan(WindowShiftPlan):
    """Covers explicit clock-time windows on configured congress days, independent of the programme."""

    # Clock-planned shifts derive their GUIDs from date/start/end rather than slot indices.
    floating = False

    # Offline by default so parts do not inherit an owner's programme schedules.
    schedules_to_fit = ()

    # Mapping of congress day number -> (start_time, end_time). Times before the congress day
    # starts roll to the following morning; end <= start rolls past midnight.
    hours: dict[int, tuple[time, time]] = {}

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        congress = self._congress()
        day_start = min(congress.DAY_PARTS.values())
        windows = []
        for number, (start, end) in sorted(self.hours.items()):
            day = congress.day(number)
            opening = datetime.combine(day, start)
            if start < day_start:
                opening += timedelta(days=1)
            closing = datetime.combine(opening.date(), end)
            if end <= start:
                closing += timedelta(days=1)
            windows.append((day, opening, closing))
        return [*windows, *super().windows(room)]
