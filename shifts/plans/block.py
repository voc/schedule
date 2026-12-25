from dataclasses import replace
from datetime import date, datetime, time, timedelta

from voc import Room
from voc.tools import gen_uuid, same_room

from ..plan import ShiftPlan
from ..shift import Shift


class BlockShiftPlan(ShiftPlan):
    """Fixed clock-time blocks repeated across configured days and rooms.

    When fit_schedules are provided and fit_to_programme is True, blocks are clipped to
    the daily programme window expanded by start_offset and end_offset. When extend_last
    is True, each rotation's final block on a day is extended when the fitted window ends
    after the grid's latest planned block end. Mixed with a plan family
    that sets fit_to_programme = False (e.g. class X(NightShiftPlan, BlockShiftPlan)), say
    fit_to_programme = True in the plan to clip its blocks; the other shifts are never clipped.
    """

    # Daily (start, end) time tuples, or a dict of named rotations (e.g. {"A": [...], "B": [...]}).
    blocks: list[tuple[time, time]] | dict[str, list[tuple[time, time]]] = []

    # Congress day numbers (1 = first programme day, 0 = day before). None uses all programme days.
    days: list[int] | None = None

    # Rooms whose shifts on a day cannot start until after that room's last event ends.
    start_after_programme: list[Room] = []

    # Rooms whose shifts cannot start until after the latest generated shift of every other plan there.
    start_after_latest_shift: list[Room] = []

    # Extend each rotation's final block when a day's fitted end exceeds the grid's latest block end.
    extend_last: bool = False

    def _planned(self) -> list[tuple[int, str | None, Shift]]:
        return [*self._fitted_blocks(), *super()._planned()]

    def _blocks(self) -> list[tuple[int, str | None, Shift]]:
        """Generate planned (day_number, rotation, Shift) tuples with stable per-block GUIDs."""
        congress = self._congress()
        rotations = self._rotations()
        if not any(rotations.values()):
            return []

        day_start = self._day_start()
        first_day, last_day = congress.event_dates(congress._year())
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
        day_start = self._day_start()
        rotations = self.blocks if isinstance(self.blocks, dict) else {None: self.blocks}
        return {
            name: sorted(times, key=lambda pair: (pair[0] < day_start, pair[0], pair[1]))
            for name, times in rotations.items()
        }

    def _day_start(self) -> time:
        # Congress day opening boundary; blocks starting before it roll over to the next morning.
        return min(self._congress().DAY_PARTS.values())

    def _extend_last_blocks(self, planned: list[tuple[int, str | None, Shift]]) -> list[Shift]:
        """Extend each rotation's final block on a day when `last_event + end_offset` exceeds the grid end."""
        congress = self._congress()
        bounds = self._bounds()
        if not bounds:
            return [shift for _, _, shift in planned]

        by_day_room: dict[tuple[int, int], list[int]] = {}
        for index, (day, _, shift) in enumerate(planned):
            by_day_room.setdefault((day, id(shift.location)), []).append(index)

        shifts = [shift for _, _, shift in planned]
        for (day, _), indices in by_day_room.items():
            day_bounds = bounds.get(congress.day(day))
            if day_bounds is None:
                continue
            closing = day_bounds[1] + self.end_offset
            grid_end = max(shifts[i].ts_end for i in indices)
            if closing <= grid_end:
                continue
            extra = closing - grid_end
            last_by_rotation: dict[str | None, int] = {}
            for i in indices:
                _, rotation, _ = planned[i]
                prev = last_by_rotation.get(rotation)
                if prev is None or shifts[i].ts_end >= shifts[prev].ts_end:
                    last_by_rotation[rotation] = i
            for i in last_by_rotation.values():
                shifts[i] = shifts[i].moved(shifts[i].ts_start, shifts[i].ts_end + extra)
        return shifts

    def _fitted_blocks(self) -> list[tuple[int, str | None, Shift]]:
        """Clip the planned blocks to the programme before they are named, so labels and counters match the result."""
        planned = self._blocks()
        if not planned:
            return []
        congress = self._congress()
        blocks = {shift.source_guid: (day, rotation) for day, rotation, shift in planned}
        shifts = [shift for _, _, shift in planned]
        if self.fit_to_programme and self.fit_schedules:
            if self.extend_last:
                shifts = self._extend_last_blocks(planned)
            shifts = Shift.fit_windows(shifts, self._fit_windows())
        fitted = []
        for shift in shifts:
            day, rotation = blocks[shift.source_guid]
            shift = self._after_programme(shift, congress.day(day))
            if shift is not None:
                shift = self._after_latest_shift(shift, congress.day(day))
            if shift is not None:
                fitted.append((day, rotation, shift))
        return fitted

    def _fit(self, shifts: list[Shift]) -> list[Shift]:
        # Blocks are clipped in _planned(); shifts mixed in from other plan families are never clipped.
        return shifts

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

    def _after_latest_shift(self, shift: Shift, day: date) -> Shift | None:
        """Trim or drop a block until every other plan's shifts in its room through `day` have ended."""
        room = shift.location
        if not any(same_room(busy, room.name, room.guid) for busy in self.start_after_latest_shift):
            return shift
        before = datetime.combine(day + timedelta(days=1), self._day_start())
        latest = self._generation_context.latest_end(room, type(self).__name__, before=before)
        if latest is None:
            return shift
        start = max(shift.ts_start, latest)
        return shift.moved(start, shift.ts_end) if start < shift.ts_end else None
