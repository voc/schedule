from datetime import date, datetime, time, timedelta

from voc import Room

from .window import WindowShiftPlan


class UntilProgrammeShiftPlan(WindowShiftPlan):
    """Covers each room from declared clock start times until its next first event + start_offset.

    Intermediate dark days must be listed in `cover_days`; `latest_opening` optionally skips
    rooms whose opening event on that day starts later than the given clock time.
    """

    # Congress day number -> start time. Times before the congress day starts (earliest DAY_PARTS
    # boundary) belong to the following morning, so {0: time(0)} starts at midnight after day 0.
    starts: dict[int, time] = {}

    # Congress days without programme that may be bridged before the opening programme day.
    cover_days: tuple[int, ...] = ()

    # Optional latest opening clock time on the opening day; later openings produce no shifts.
    latest_opening: time | None = None

    # Compute openings per room; set False to use the overall programme opening across all rooms.
    per_room = True

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        congress = self._congress()
        day_start = min(congress.DAY_PARTS.values())
        bounds = self._bounds(room if self.per_room else None)
        openings = sorted((first + self.start_offset, day) for day, (first, _) in bounds.items())
        windows = []
        for number, start in sorted(self.starts.items()):
            day = congress.day(number)
            since = datetime.combine(day, start)
            if start < day_start:
                since += timedelta(days=1)
            until, opens = next((opening for opening in openings if opening[0] > since), (None, None))
            if until is None or opens < day:
                continue
            missing = [day + timedelta(days=offset) for offset in range(1, (opens - day).days)]
            if not all(congress.day_number(missing_day) in self.cover_days for missing_day in missing):
                continue
            if self.latest_opening is not None:
                cap = datetime.combine(opens, self.latest_opening)
                if self.latest_opening < day_start:
                    cap += timedelta(days=1)
                if until > cap:
                    continue
            windows.extend(self._windows_by_day(room, day, since, until, max(day, opens - timedelta(days=1))))
        return [*windows, *super().windows(room)]

    def _block(self, start: datetime, end: datetime) -> str:
        # Label overnight/pre-programme shifts by their starting day part, matching NightShiftPlan.
        return self._congress().day_part(start.time(), start.time())
