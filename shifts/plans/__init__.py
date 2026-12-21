"""Reusable shift plan classes, one plan class per module."""

from ..plan import ShiftPlan
from .block import BlockShiftPlan
from .break_focused import BreakFocusedShiftPlan
from .entry import EntryShiftPlan
from .hours import HoursShiftPlan
from .night import NightShiftPlan
from .programme import ProgrammeShiftPlan
from .window import WindowShiftPlan

__all__ = [
    "ShiftPlan",
    "BlockShiftPlan",
    "EntryShiftPlan",
    "WindowShiftPlan",
    "ProgrammeShiftPlan",
    "BreakFocusedShiftPlan",
    "NightShiftPlan",
    "HoursShiftPlan",
]
