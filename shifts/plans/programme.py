from datetime import date, datetime

from voc import Room

from .window import WindowShiftPlan


class ProgrammeShiftPlan(WindowShiftPlan):
    """Covers each day's programme from earliest start + start_offset to latest end + end_offset."""

    # Compute bounds per room; set False to share overall programme bounds across all rooms.
    per_room = True

    def windows(self, room: Room) -> list[tuple[date, datetime, datetime]]:
        bounds = self._bounds(room if self.per_room else None)
        windows = [(day, first + self.start_offset, last + self.end_offset) for day, (first, last) in bounds.items()]
        return [*windows, *super().windows(room)]
