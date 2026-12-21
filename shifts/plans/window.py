from abc import abstractmethod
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

    @abstractmethod
    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        """Return (schedule_day, start, end) intervals to cover for `room`."""

    def cut(self, room: Room, day: date, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        """Partition a single window into (start, end) shift spans."""
        if self.length is None:
            if end - start >= timedelta(days=1):
                raise ValueError(f"{type(self).__name__} needs a length: {room.name} is to be covered for a day or more from {start}")
            return [(start, end)]
        return self.slices(start, end, self.length, self.overlap, self.rest)

    @property
    def shifts(self) -> list[Shift]:
        shifts = []
        for room in self._rooms():
            slots: dict[date, int] = {}
            for day, opening, closing in self.windows(room):
                for start, end in self.cut(room, day, opening, closing):
                    slot = slots.get(day, 0)
                    slots[day] = slot + 1
                    guid = self._slot_guid(room, day, slot) if self.floating else None
                    shifts.append((self._congress().day_number(day), None, self._shift(start, end, room, source_guid=guid)))
        return self._named(shifts)
