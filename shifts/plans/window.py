from datetime import date, datetime, timedelta

from voc import Room

from ..plan import ShiftPlan
from ..shift import Shift


class WindowShiftPlan(ShiftPlan):
    """Base class for plans that split per-room time windows into fixed-length shifts."""

    fit_to_programme = False

    # Target shift duration; None creates a single shift covering each window.
    length: timedelta | None = None

    # Handover overlap between consecutive shifts.
    overlap = timedelta()

    # Minimum trailing remainder to keep as its own shift (None defaults to length / 2).
    rest: timedelta | None = None

    # Floating windows follow the programme, so GUIDs are keyed by (room, day, slot) rather than clock times.
    floating = True

    @staticmethod
    def slices(
        start: datetime,
        end: datetime,
        length: timedelta,
        overlap: timedelta = timedelta(),
        rest: timedelta | None = None,
    ) -> list[tuple[datetime, datetime]]:
        """Split [start, end) into shifts of duration `length`, optionally overlapping by `overlap`.

        If the trailing remainder is shorter than `rest` (default: `length / 2`), it is merged
        into the preceding shift rather than creating a short final shift.
        """
        if length <= timedelta() or not timedelta() <= overlap < length:
            raise ValueError(f"Shifts need a length and an overlap shorter than it, not {length} and {overlap}")

        cut = []
        cursor = start
        while cursor < end:
            stop = min(cursor + length, end)
            cut.append((cursor, stop))
            if stop == end:
                break
            cursor += length - overlap

        if len(cut) > 1 and cut[-1][1] - cut[-1][0] < (length / 2 if rest is None else rest):
            cut[-2:] = [(cut[-2][0], cut[-1][1])]
        return cut

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        """Return (schedule_day, start, end) intervals to cover for `room`.

        Plan families return their own windows followed by super().windows(room).
        """
        return []

    def cut(self, room: Room, day: date, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        """Partition a single window into (start, end) shift spans."""
        if self.length is None:
            if end - start >= timedelta(days=1):
                raise ValueError(f"{type(self).__name__} needs a length: {room.name} is to be covered for a day or more from {start}")
            return [(start, end)]
        return self.slices(start, end, self.length, self.overlap, self.rest)

    def _windows_by_day(
        self,
        room: Room,
        first_day: date,
        since: datetime,
        until: datetime,
        last_day: date,
    ) -> list[tuple[date, datetime, datetime]]:
        """Split [since, until) into one window per congress day in [first_day, last_day]."""
        if since >= until:
            return []
        if first_day >= last_day:
            return [(first_day, since, until)]
        day_start = min(self._congress().DAY_PARTS.values())
        shift_day = timedelta(hours=day_start.hour, minutes=day_start.minute, seconds=day_start.second)
        if self.length is None:
            days = [first_day + timedelta(days=offset) for offset in range((last_day - first_day).days + 1)]
            splits = [
                (day, boundary)
                for day in days[1:]
                if since < (boundary := datetime.combine(day, day_start)) < until
            ]
            start_day = max(first_day, min((since - shift_day).date(), last_day))
            points = [since, *(boundary for _, boundary in splits), until]
            labels = [start_day, *(day for day, _ in splits)]
            return [
                (label, begin, finish)
                for label, begin, finish in zip(labels, points, points[1:])
                if begin < finish
            ]
        windows: list[tuple[date, datetime, datetime]] = []
        for start, end in self.cut(room, first_day, since, until):
            on = max(first_day, min((start - shift_day).date(), last_day))
            if windows and windows[-1][0] == on:
                windows[-1] = (on, windows[-1][1], end)
            else:
                windows.append((on, start, end))
        return windows

    def _planned(self) -> list[tuple[int, None, Shift]]:
        shifts = []
        for room in self._rooms():
            slots: dict[date, int] = {}
            for day, opening, closing in self.windows(room):
                for start, end in self.cut(room, day, opening, closing):
                    slot = slots.get(day, 0)
                    slots[day] = slot + 1
                    guid = self._slot_guid(room, day, slot) if self.floating else None
                    shifts.append((self._congress().day_number(day), None, self._shift(start, end, room, source_guid=guid)))
        return [*shifts, *super()._planned()]
