from datetime import date, datetime, timedelta

from voc import Room

from .window import WindowShiftPlan


class NightShiftPlan(WindowShiftPlan):
    """Covers overnight gaps between consecutive programme days.

    Each night runs from day N's last event + end_offset to day N+1's first event + start_offset.
    """

    # Compute bounds per room; set False to use overall programme bounds across all rooms.
    per_room = True

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        bounds = self._bounds(room if self.per_room else None)
        days = list(bounds)
        nights = []
        for day, morning in zip(days, days[1:]):
            start = bounds[day][1] + self.end_offset
            end = bounds[morning][0] + self.start_offset
            # Only bridge directly adjacent days with a positive overnight interval.
            if morning - day == timedelta(days=1) and start < end:
                nights.append((day, start, end))
        return nights

    def _block(self, start: datetime, end: datetime) -> str:
        # Label overnight shifts by their starting day part regardless of morning end time.
        return self._congress().day_part(start.time(), start.time())
