"""Shift plan models and discovery for conference shift schedule generation.

Event-specific plans live in ccc/<event>/shifts/ and subclass one of:

    BlockShiftPlan            fixed clock-time blocks, optionally clipped to programme bounds
    EntryShiftPlan            one shift per event (or run of consecutive events)
    ProgrammeShiftPlan        fixed-duration shifts covering each day's programme bounds
    BreakFocusedShiftPlan     grid-aligned shifts avoiding handovers during inter-talk pauses
    NightShiftPlan            overnight shifts between consecutive programme days
    HoursShiftPlan            fixed-duration shifts covering explicit per-day clock hours

Each plan declares its congress, rooms, optional schedules_to_fit, and team/name
(formatted as e.g. "Opening + card10 (Heralds/1/Morning#1)" or "(C3VocHelpdesk/1/Morning#1)"). Use ShiftPlan.load_plans() or
load_plans() to discover all concrete plans for an event.
"""

from .export import export_shift_schedules, shift_day, shift_schedule
from .plan import ShiftPlan
from .plans import (
    BlockShiftPlan,
    BreakFocusedShiftPlan,
    EntryShiftPlan,
    HoursShiftPlan,
    NightShiftPlan,
    ProgrammeShiftPlan,
    WindowShiftPlan,
)
from .shift import Shift

load_plans = ShiftPlan.load_plans

__all__ = [
    "Shift", "ShiftPlan", "load_plans",
    "export_shift_schedules", "shift_day", "shift_schedule",
    "BlockShiftPlan", "EntryShiftPlan", "WindowShiftPlan",
    "ProgrammeShiftPlan", "BreakFocusedShiftPlan", "NightShiftPlan", "HoursShiftPlan",
]
