from datetime import date, datetime, time, timedelta

from voc import Room

from .window import WindowShiftPlan


class AfterProgrammeShiftPlan(WindowShiftPlan):
    """Covers each room from its programme closing (last event + end_offset) until a declared clock time.

    Symmetric counterpart to UntilProgrammeShiftPlan. Intermediate dark days between the closing
    programme day and the target end day must be listed in `cover_days`.
    """

    # Congress day number -> target end time. Times at or before the congress day boundary
    # (earliest DAY_PARTS boundary) belong to the following morning, so {4: time(2)} ends at 02:00.
    ends: dict[int, time] = {}

    # Congress days without programme that may be bridged after the closing programme day.
    cover_days: tuple[int, ...] = ()

    # Compute closings per room; set False to use the overall programme closing across all rooms.
    per_room = True

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        congress = self._congress()
        day_start = min(congress.DAY_PARTS.values())
        bounds = self._bounds(room if self.per_room else None)
        closings = sorted(((day, last + self.end_offset) for day, (_, last) in bounds.items()), reverse=True)
        windows = []
        for number, end in sorted(self.ends.items()):
            target_day = congress.day(number)
            until = datetime.combine(target_day, end)
            if end <= day_start:
                until += timedelta(days=1)
            closed_day, since = next(
                ((prog_day, closed) for prog_day, closed in closings if prog_day <= target_day),
                (None, None),
            )
            if since is None or since >= until:
                continue
            missing = [closed_day + timedelta(days=offset) for offset in range(1, (target_day - closed_day).days + 1)]
            if not all(congress.day_number(missing_day) in self.cover_days for missing_day in missing):
                continue
            windows.extend(self._windows_by_day(room, closed_day, since, until, target_day))
        return [*windows, *super().windows(room)]

    def _block(self, start: datetime, end: datetime) -> str:
        # Label post-programme shifts by their starting day part, matching NightShiftPlan.
        return self._congress().day_part(start.time(), start.time())
