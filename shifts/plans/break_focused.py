from datetime import date, datetime, time, timedelta

from voc import Room

from ..shift import Shift
from .window import WindowShiftPlan


class BreakFocusedShiftPlan(WindowShiftPlan):
    """Grid-aligned contiguous shifts avoiding handovers during inter-talk pauses.

    Each continuous stretch of programme in a room is covered from start_offset before its
    first event to end_offset after its last event, rounded outward to `grid` boundaries.
    Gaps longer than `longest` split a day into separate stretches.

    Shift boundaries are chosen by dynamic programming minimizing, in lexicographic priority:
    1. Total seconds outside [shortest, longest]
    2. Number of handovers falling inside a pause between events
    3. Pause-margin penalty plus deviation from target `length`
    On equal cost, earlier last-handover timestamps win.
    """

    # Target shift duration and allowed [shortest, longest] range; `rest` is unused here.
    length = timedelta(hours=2)
    shortest = timedelta(hours=1, minutes=30)
    longest = timedelta(hours=2, minutes=30)

    # Shift boundaries align to multiples of `grid` from midnight.
    grid = timedelta(minutes=15)

    # Preferred buffer around pauses to avoid handovers close to audience ingress/egress.
    margin = timedelta(minutes=15)

    # Penalty weight for a handover directly adjacent to a pause (in grid steps of length deviation).
    _NEXT_TO_A_PAUSE = 3

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        lengths = (self.shortest, self.length, self.longest)
        if self.grid <= timedelta() or timedelta(days=1) % self.grid:
            raise ValueError(f"{type(self).__name__} needs a grid that divides the day")
        if None in lengths or self.shortest <= timedelta() or any(length % self.grid for length in lengths) or sorted(lengths) != list(lengths):
            raise ValueError(
                f"{type(self).__name__} needs a shortest, a usual and a longest shift in this order, "
                "each longer than nothing and a number of steps of its grid"
            )
        if self.overlap:
            raise ValueError(f"{type(self).__name__} hands over at one moment, its shifts do not overlap")
        if self.margin < timedelta():
            raise ValueError(f"{type(self).__name__} needs a margin that is not negative")

        windows = []
        for day, entries in self._entries(room).items():
            for stretch in self._stretches(self._busy(entries)):
                start, end = self._bounds_of(stretch)
                if start < end:
                    windows.append((day, start, end))
        return [*windows, *super().windows(room)]

    def cut(self, room: Room, day: date, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        """Partition one programme stretch into optimal grid-aligned shift spans."""
        stretches = self._stretches(self._busy(self._entries(room)[day]))
        stretch = next(stretch for stretch in stretches if self._bounds_of(stretch) == (start, end))
        # Pauses exist only between events inside the stretch, not before/after it.
        pauses = [(before[1], after[0]) for before, after in zip(stretch, stretch[1:])]

        moments = [start + self.grid * index for index in range((end - start) // self.grid + 1)]
        # Integer scaling keeps length deviation and margin penalties comparable without floats.
        weight = self._seconds(self.margin) or 1
        best: dict[datetime, tuple[tuple[int, int, int], datetime | None]] = {start: ((0, 0, 0), None)}
        for moment in moments[1:]:
            in_pause, near = (0, 0) if moment == end else self._change(pauses, moment)
            for before in moments:
                if before == moment:
                    break
                span = moment - before
                outside = max(self.shortest - span, span - self.longest, timedelta())
                unusual = abs(span - self.length)
                so_far = best[before][0]
                cost = (
                    so_far[0] + self._seconds(outside),
                    so_far[1] + in_pause,
                    so_far[2] + near + self._seconds(unusual) * weight,
                )
                if moment not in best or cost < best[moment][0]:
                    best[moment] = (cost, before)

        shifts = []
        moment = end
        while moment != start:
            before = best[moment][1]
            shifts.append((before, moment))
            moment = before
        return shifts[::-1]

    def _change(self, pauses: list[tuple[datetime, datetime]], moment: datetime) -> tuple[int, int]:
        """Return (in_pause_flag, margin_penalty) for a handover at `moment`."""
        near = timedelta()
        for begin, finish in pauses:
            if begin <= moment <= finish:
                return 1, 0
            distance = begin - moment if moment < begin else moment - finish
            near = max(near, self.margin - distance)
        return 0, self._NEXT_TO_A_PAUSE * self._seconds(near) * self._seconds(self.grid)

    def _stretches(self, busy: list[tuple[datetime, datetime]]) -> list[list[tuple[datetime, datetime]]]:
        """Split merged busy intervals into separate stretches wherever an unbridgeable gap occurs."""
        stretches = [[busy[0]]]
        for before, after in zip(busy, busy[1:]):
            apart = self._bounds_of([after])[0] - self._bounds_of([before])[1]
            if after[0] - before[1] > self.longest and apart >= timedelta():
                stretches.append([])
            stretches[-1].append(after)
        return stretches

    def _bounds_of(self, stretch: list[tuple[datetime, datetime]]) -> tuple[datetime, datetime]:
        """Apply start_offset/end_offset to a stretch and round outward to grid boundaries."""
        start, end = stretch[0][0] + self.start_offset, stretch[-1][1] + self.end_offset
        midnight = datetime.combine(start.date(), time())
        return midnight + (start - midnight) // self.grid * self.grid, midnight - (midnight - end) // self.grid * self.grid

    @staticmethod
    def _seconds(length: timedelta) -> int:
        return length // timedelta(seconds=1)

    @staticmethod
    def _busy(entries: list[Shift]) -> list[tuple[datetime, datetime]]:
        """Merge overlapping or adjacent event intervals into sorted non-overlapping spans."""
        busy: list[tuple[datetime, datetime]] = []
        for entry in entries:
            if busy and entry.ts_start <= busy[-1][1]:
                busy[-1] = (busy[-1][0], max(busy[-1][1], entry.ts_end))
            else:
                busy.append((entry.ts_start, entry.ts_end))
        return busy
