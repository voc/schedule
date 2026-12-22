import re
from datetime import timedelta

from voc.tools import gen_uuid

from ..plan import ShiftPlan
from ..shift import Shift

_SUBTITLE_RE = re.compile(r":\s+|\s+[-–—]\s+|[?!]+\s+")


class EntryShiftPlan(ShiftPlan):
    """Generates one shift per event (or per run of up to `merge` consecutive events) in each room.

    start_offset and end_offset apply to the first and last shift of each room-day,
    taking precedence whenever they extend further than `lead` / `lag`.
    """

    fit_to_programme = False

    # Maximum consecutive events combined into a single shift.
    merge = 1

    # Buffer before a shift's first event and after its last event.
    lead = timedelta()
    lag = timedelta()

    # Minimum gap between events that forces a new shift instead of merging.
    break_length = timedelta(minutes=45)

    # Maximum character length for each shortened talk title when merging 2+ talks.
    title_max_length = 30

    @staticmethod
    def shorten_title(title: str, max_length: int = 30) -> str:
        """Shorten a talk title for merged shift names by dropping subtitles and truncating at a word boundary."""
        text = " ".join(title.split())
        if not text:
            return ""
        head = _SUBTITLE_RE.split(text, maxsplit=1)[0].rstrip(" ,;:-–—.")
        if not head:
            head = text
        if len(head) <= max_length:
            return head
        limit = max(1, max_length - 1)
        kept: list[str] = []
        length = 0
        for word in head.split():
            added = len(word) if not kept else len(word) + 1
            if length + added > limit:
                break
            kept.append(word)
            length += added
        prefix = " ".join(kept).rstrip(" ,;:-–—.") if kept else head[:limit].rstrip(" ,;:-–—.")
        return f"{prefix}…"

    def _group_detail(self, group: list[Shift]) -> str | None:
        titles = [" ".join(entry.name.split()) for entry in group if entry.name and entry.name.strip()]
        if not titles:
            return None
        if len(titles) == 1:
            return titles[0]
        return " + ".join(self.shorten_title(title, self.title_max_length) for title in titles)

    @property
    def shifts(self) -> list[Shift]:
        shifts = []
        for room in self._rooms():
            for day, entries in self._entries(room).items():
                groups = self._groups(entries)
                for index, group in enumerate(groups):
                    lead, lag = self.lead, self.lag
                    if index == 0:
                        lead = max(lead, -self.start_offset)
                    if index == len(groups) - 1:
                        lag = max(lag, self.end_offset)
                    start = group[0].ts_start - lead
                    end = max(entry.ts_end for entry in group) + lag

                    detail = self._group_detail(group)
                    shifts.append((
                        self._congress().day_number(day),
                        None,
                        self._shift(start, end, room, source_guid=self._group_guid(group)),
                        detail,
                    ))
        return self._named(shifts)

    def _groups(self, entries: list[Shift]) -> list[list[Shift]]:
        groups: list[list[Shift]] = []
        for entry in entries:
            if groups and len(groups[-1]) < self.merge:
                last_end = max(previous.ts_end for previous in groups[-1])
                if entry.ts_start - last_end < self.break_length:
                    groups[-1].append(entry)
                    continue
            groups.append([entry])
        return groups

    @staticmethod
    def _group_guid(group: list[Shift]) -> str | None:
        # Derive a stable GUID from the constituent event GUIDs so time changes keep the shift ID.
        guids = [entry.source_guid for entry in group]
        if not all(guids):
            return None
        return guids[0] if len(guids) == 1 else gen_uuid("+".join(guids))
