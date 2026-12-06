# 0009. Order of events

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

A schema pull request mentioned that events should be sorted by date and room order, but the schema
does not say so. Implementers asked whether this is binding.

## Decision

The order of `schedule.events` is required. Producers sort events by start time. Events with the
same start time are sorted by the order of their room in `conference.rooms`; events without a room
(e.g. `MetaEvent`s for all rooms, or events with only a `location`) come first within their time slot.
The order of unscheduled events (without a start time, e.g. in a `DRAFT` schedule) is not defined;
producers typically keep the order in which they were created or submitted.

## Open questions

- JSON Schema cannot check the order. Should the rule tests or a separate checker verify it?

## Consequences

- The description of `schedule.events` states the order.
- Consumers may rely on it, e.g. for streaming parsers or simple list views without re-sorting.
