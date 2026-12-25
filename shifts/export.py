"""Reusable helpers for turning ShiftPlan outputs into schedule JSON/XML exports."""

import os
from collections.abc import Sequence
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

import shifts
from voc import Event, Logger, Schedule, ScheduleDay
from voc import tools as voc_tools

from .plan import GenerationContext

if TYPE_CHECKING:
    from .plan import ShiftPlan
    from .shift import Shift


def shift_day(congress, index: int, day: date, start: time | None = None) -> ScheduleDay:
    """Return a contiguous 24-hour ScheduleDay starting at `start` (default: earliest DAY_PARTS boundary)."""
    opening_time = min(congress.DAY_PARTS.values()) if start is None else start
    zone = congress.tz()
    opening = zone.localize(datetime.combine(day, opening_time))
    closing = zone.localize(datetime.combine(day + timedelta(days=1), opening_time))
    return ScheduleDay(json={
        "index": index + 1,
        "date": day.isoformat(),
        "day_start": opening.isoformat(),
        "day_end": closing.isoformat(),
        "rooms": {},
    })


def shift_schedule(congress, title: str, shift_list: Sequence["Shift"]) -> Schedule:
    """Create an empty Schedule spanning the congress dates and every day a shift starts on."""
    first_day, last_day = congress.event_dates(congress._year())
    # Shift days start at the earliest DAY_PARTS boundary so post-midnight shifts belong to the previous day.
    day_start = min(congress.DAY_PARTS.values())
    days = [(shift.ts_start - timedelta(hours=day_start.hour, minutes=day_start.minute)).date() for shift in shift_list]
    # Start on Day 0 (day before the programme) at the latest, matching 39C3 block schedules.
    first = min([first_day - timedelta(days=1), *days])
    last = max([last_day, *days])
    count = (last - first).days + 1
    zone = congress.tz()

    schedule = Schedule(
        version=datetime.now().strftime("%Y-%m-%d %H:%M"),
        conference={
            "acronym": congress._acronym().lower(),
            "title": title,
            "start": first.isoformat(),
            "end": last.isoformat(),
            "daysCount": count,
            "timeslot_duration": "00:15",
            "time_zone_name": zone.zone,
        },
    )
    # Schedule defaults to 23-hour days, leaving a 1-hour gap; shift schedules need contiguous 24-hour days.
    schedule["conference"]["days"] = [shift_day(congress, index, first + timedelta(days=index), day_start) for index in range(count)]
    return schedule


def export_shift_schedules(
    congress,
    selected_plans: Sequence[str] = (),
    feeds: dict | None = None,
    log: Logger | None = None,
) -> dict[str, type["ShiftPlan"]]:
    """Export shift schedules for all plans of `congress` (or those named in `selected_plans`)."""
    xc3 = congress._acronym()
    tz = congress.tz()
    logger = log or Logger(__name__)

    all_plans = shifts.load_plans(xc3)
    plans = all_plans
    if selected_plans:
        unknown = set(selected_plans) - plans.keys()
        if unknown:
            available = ", ".join(sorted(plans)) or "(none)"
            raise LookupError(f"Unknown shift plans: {', '.join(sorted(unknown))}. Available: {available}")
        plans = {name: plans[name] for name in selected_plans}

    # Use the plan's module name as export filename prefix and event type (like "block" in 39C3).
    exports: dict[str, str] = {}
    for name, plan in plans.items():
        export_name = plan.__module__.rsplit(".", 1)[-1]
        if export_name in exports.values():
            other = next(plan_name for plan_name in exports if exports[plan_name] == export_name)
            raise ValueError(f"Shift plans {other} and {name} would both be exported as {export_name}")
        exports[name] = export_name

    # Share a feed cache across plans so each remote schedule URL is fetched once.
    shared_feeds = {} if feeds is None else dict(feeds)
    context = GenerationContext(all_plans, shared_feeds)
    last_error: Exception | None = None
    for name, plan_class in plans.items():
        print(name)
        export_name = exports[name]
        tmp_prefix = f".{export_name}.tmp"
        try:
            fitted = context.shifts(name)
            while context.warnings:
                logger.warning(f" {context.warnings.pop(0)}")
            schedule = shift_schedule(congress, f"{xc3} {plan_class._identifier()}", fitted)
            slugs: set[str] = set()
            used_ids: set[int] = set()
            rooms_by_name: dict[str, str] = {}
            rooms_by_guid: dict[str, str] = {}
            for shift in fitted:
                # Display names are applied only here; generation used the canonical room.
                room = shift.location.displayed()
                if room.name in rooms_by_name and rooms_by_name[room.name] != room.uid:
                    raise ValueError(f"Shift plan {name} exports two different rooms as {room.name!r}")
                if room.uid in rooms_by_guid and rooms_by_guid[room.uid] != room.name:
                    raise ValueError(
                        f"Shift plan {name} exports room {room.uid} under two names: "
                        f"{rooms_by_guid[room.uid]!r} and {room.name!r}"
                    )
                rooms_by_name[room.name] = room.uid
                rooms_by_guid[room.uid] = room.name

                title = shift.name or f"{shift.start:%H:%M}-{shift.end:%H:%M}"
                slug = [xc3.lower(), voc_tools.normalise_string(title)]
                if not shift.name or not slug[1] or "-".join(slug) in slugs:
                    # Append a GUID prefix when unnamed, non-alphanumeric, or colliding to satisfy XSD slug rules.
                    slug.append(shift.guid[:8])
                slug_str = "-".join(filter(None, slug))
                slugs.add(slug_str)

                event_id = voc_tools.get_id(shift.guid, length=6)
                while event_id in used_ids:
                    event_id += 1
                used_ids.add(event_id)

                schedule.add_room(room)
                event = Event(
                    id=event_id,
                    title=title,
                    subtitle="",
                    slug=slug_str,
                    start=tz.localize(shift.ts_start),
                    end=tz.localize(shift.ts_end),
                    guid=shift.guid,
                    room=room,
                    type=export_name,
                    language=None,
                    persons=[],
                    links=[],
                    # Pass a fresh dict to avoid sharing Event.__init__'s mutable default dict.
                    data={},
                )
                # Event.__init__ drops an empty URL; the v1 schema requires the field.
                event["url"] = ""
                schedule.add_event(event)

            schedule.export(tmp_prefix)
            for ext in ("json", "xml"):
                os.replace(f"{tmp_prefix}.schedule.{ext}", f"{export_name}.schedule.{ext}")
        except Exception as e:
            for ext in ("json", "xml"):
                tmp_file = f"{tmp_prefix}.schedule.{ext}"
                if os.path.exists(tmp_file):
                    os.unlink(tmp_file)
            logger.error(f" Shift plan {name} failed, keeping previous {export_name} schedule: {e}")
            last_error = e

    if last_error is not None:
        raise last_error
    return plans


__all__ = ["export_shift_schedules", "shift_day", "shift_schedule"]
