# 0009. Order of events

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

A schema pull request mentioned that events should be sorted by date and room order, but the schema
does not say so. Implementers asked whether this is binding.

## Decision

The order of `schedule.events` is required. Producers sort events by start time, and events with the
same start time by the order of their room in `conference.rooms`.

## Open questions

- Is this the sort key (start time, then room order)? Where do events without a room go, e.g.
  `MetaEvent`s for all rooms, events with only a `location`, or unscheduled events in a `DRAFT` schedule?
- JSON Schema cannot check the order. Should the rule tests or a separate checker verify it?

## Consequences

- The description of `schedule.events` states the order.
- Consumers may rely on it, e.g. for streaming parsers or simple list views without re-sorting.
