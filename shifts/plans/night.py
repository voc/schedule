from datetime import date, datetime, timedelta

from voc import Room

from .window import WindowShiftPlan


class NightShiftPlan(WindowShiftPlan):
    """Covers overnight gaps between consecutive programme days.

    Each night runs from day N's last event + end_offset to day N+1's first event + start_offset.
    """

    # Compute bounds per room; set False to use overall programme bounds across all rooms.
    per_room = True

    # Congress days without programme that may be bridged between two programme days.
    cover_days: tuple[int, ...] = ()

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        congress = self._congress()
        bounds = self._bounds(room if self.per_room else None)
        days = list(bounds)
        nights = []
        for day, morning in zip(days, days[1:]):
            start = bounds[day][1] + self.end_offset
            end = bounds[morning][0] + self.start_offset
            if start >= end:
                continue
            missing = [day + timedelta(days=number) for number in range(1, (morning - day).days)]
            if not all(congress.day_number(missing_day) in self.cover_days for missing_day in missing):
                continue
            nights.extend(self._windows_by_day(room, day, start, end, morning - timedelta(days=1)))
        return [*nights, *super().windows(room)]

    def _block(self, start: datetime, end: datetime) -> str:
        # Label overnight shifts by their starting day part regardless of morning end time.
        return self._congress().day_part(start.time(), start.time())
