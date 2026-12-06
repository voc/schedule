# 0014. Event types

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`Event.type` is an enum (`TALK`, `WORKSHOP`, …, `OTHER`). Producers such as pretalx let organisers
define their own session types, so the pretalx exporter currently exports every session as `OTHER`.

Consumers that merge several schedules into one (e.g. C3VOC's Congress schedule) have so far needed
mapping tables to turn each source's free-text types into common ones, e.g.
`harmonize_event_type()` in `voc/tools.py`.

## Decision

- Producers let the organiser choose the matching schedule2 type for each of their own session types,
  and export that type.
- Producers may offer more options in their own interface, but the export uses the schedule2 enum.
- The enum is meant to make mapping tables in consumers unnecessary. New types are added to the enum
  (which is not breaking, as consumers must ignore unknown enum values; see ADR 0004).

## Consequences

- The pretalx exporter needs a setting that maps each pretalx session type to a schedule2 type,
  instead of exporting `OTHER` for everything.
- Merging scripts in this repository can drop their type mapping tables for schedule2 sources.
