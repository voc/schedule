# 0010. Meta events without a room

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`MetaEvent` items (type `BREAK` or `META`) have an optional `room`. The schema does not say what it
means when the room is missing. The schema also has an open `$TODO` about allowing several rooms.

## Decision

A `MetaEvent` without a `room` applies to all rooms, e.g. a dinner break for the whole conference.

## Open questions

- Should a `MetaEvent` be able to apply to several, but not all, rooms (e.g. a list of rooms)?

## Consequences

- The description of `MetaEvent.room` states the meaning; the `$TODO` is resolved or turned into
  the open question above.
- Producers export conference-wide breaks once, without a room, instead of once per room.
