"""Shift plan models and discovery for conference shift schedule generation.

Event-specific plans live in ccc/<event>/shifts/ and subclass one of:

    BlockShiftPlan            fixed clock-time blocks, optionally clipped to programme bounds
    EntryShiftPlan            one shift per event (or run of consecutive events)
    ProgrammeShiftPlan        fixed-duration shifts covering each day's programme bounds
    BreakFocusedShiftPlan     grid-aligned shifts avoiding handovers during inter-talk pauses
    NightShiftPlan            overnight shifts between consecutive programme days
    HoursShiftPlan            fixed-duration shifts covering explicit per-day clock hours
    UntilProgrammeShiftPlan   fixed-duration shifts from a clock time until each room's first event
    AfterProgrammeShiftPlan   fixed-duration shifts from each room's last event until a clock time

Concrete plans are fully declarative: class attributes and builders only. Additional
plan variants are declared in a `parts` tuple; having() and filter() return anonymous
variants without mutating the class they are called on.

Each plan declares its congress, unique identifier (at most 16 characters; default: class name),
rooms, and optional schedules_to_fit and scoped event filters. Shift names look like
"Opening + card10 [Heralds#1@1.Morning]" or "VOC Helpdesk#1@1.Morning".
Use ShiftPlan.load_plans() or load_plans() to discover all concrete plans for an event.
"""

from .export import export_shift_schedules, shift_day, shift_schedule
from .filters import EventFilter
from .plan import GenerationContext, ShiftPlan
from .rooms import display, hall, located, virtual
from .plans import (
    AfterProgrammeShiftPlan,
    BlockShiftPlan,
    BreakFocusedShiftPlan,
    EntryShiftPlan,
    HoursShiftPlan,
    NightShiftPlan,
    ProgrammeShiftPlan,
    UntilProgrammeShiftPlan,
    WindowShiftPlan,
)
from .shift import Shift

load_plans = ShiftPlan.load_plans

__all__ = [
    "EventFilter", "GenerationContext", "Shift", "ShiftPlan", "display", "hall", "load_plans", "located", "virtual",
    "export_shift_schedules", "shift_day", "shift_schedule",
    "AfterProgrammeShiftPlan", "BlockShiftPlan", "EntryShiftPlan", "WindowShiftPlan",
    "ProgrammeShiftPlan", "BreakFocusedShiftPlan", "NightShiftPlan", "HoursShiftPlan",
    "UntilProgrammeShiftPlan",
]
