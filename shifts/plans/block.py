from dataclasses import replace
from datetime import date, time, timedelta

from voc import Room
from voc.tools import gen_uuid, same_room

from ..plan import ShiftPlan
from ..shift import Shift


class BlockShiftPlan(ShiftPlan):
    """Fixed clock-time blocks repeated across configured days and rooms.

    When fit_schedules are provided and fit_to_programme is True, blocks are clipped to
    the daily programme window expanded by start_offset and end_offset.
    """

    # Daily (start, end) time tuples, or a dict of named rotations (e.g. {"A": [...], "B": [...]}).
    blocks: list[tuple[time, time]] | dict[str, list[tuple[time, time]]] = []

    # Congress day numbers (1 = first programme day, 0 = day before). None uses all programme days.
    days: list[int] | None = None

    # Rooms whose shifts on a day cannot start until after that room's last event ends.
    start_after_programme: list[Room] = []

    @property
    def shifts(self) -> list[Shift]:
        return self._named(self._blocks())

    def _blocks(self) -> list[tuple[int, str | None, Shift]]:
        """Generate planned (day_number, rotation, Shift) tuples with stable per-block GUIDs."""
        congress = self._congress()
        rotations = self._rotations()
        if not any(rotations.values()):
            return []

        day_start = self._day_start()
        first_day, last_day = congress.event_dates(congress.YEAR)
        days = self.days
        if days is None:
            days = range(1, (last_day - first_day).days + 2)

        blocks = []
        known = set()
        for day in sorted(days):
            for room in self._rooms():
                for rotation, times in rotations.items():
                    for start, end in times:
                        shift_date = first_day + timedelta(days=day - 1)
                        if start < day_start:
                            shift_date += timedelta(days=1)
                        shift = Shift(date=shift_date, start=start, end=end, location=room, plan=type(self).__name__)
                        # Pin source_guid to the planned block so clipping preserves its identity.
                        shift = shift.moved(shift.ts_start, shift.ts_end)
                        if rotation is not None:
                            shift = replace(shift, source_guid=gen_uuid(f"{shift.source_guid}:{rotation}"))
                        if shift.source_guid in known:
                            raise ValueError(f"{type(self).__name__} has the block {start:%H:%M}-{end:%H:%M} twice")
                        known.add(shift.source_guid)
                        blocks.append((day, rotation, shift))
        return blocks

    def _rotations(self) -> dict[str | None, list[tuple[time, time]]]:
        return self.blocks if isinstance(self.blocks, dict) else {None: self.blocks}

    def _day_start(self) -> time:
        # Earliest opening time across rotations; blocks before it roll over to the next morning.
        return min(blocks[0][0] for blocks in self._rotations().values() if blocks)

    def _fit(self, shifts: list[Shift]) -> list[Shift]:
        congress = self._congress()
        blocks = {shift.source_guid: (day, rotation) for day, rotation, shift in self._blocks()}
        fitted = []
        for shift in super()._fit(shifts):
            day, rotation = blocks[shift.source_guid]
            shift = self._after_programme(shift, congress.day(day))
            if shift is not None:
                # Recompute day-part labels and sequential counters for surviving/shortened shifts.
                fitted.append((day, rotation, replace(shift, name=None)))
        return self._named(fitted)

    def _after_programme(self, shift: Shift, day: date) -> Shift | None:
        """Trim or drop a shift if its room is in start_after_programme and still has events."""
        room = shift.location
        if not any(same_room(busy, room.name, room.guid) for busy in self.start_after_programme):
            return shift
        entries = self._entries(room).get(day)
        if not entries:
            return shift
        start = max(shift.ts_start, max(entry.ts_end for entry in entries))
        return shift.moved(start, shift.ts_end) if start < shift.ts_end else None
