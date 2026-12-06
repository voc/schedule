# 0005. Extensibility of schedule2

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177 https://github.com/voc/schedule/issues/191

## Context

Most schedule2 objects reject unknown fields (`additionalProperties: false`): `Schedule`,
`Conference`, `Day`, `Event`, `MetaEvent`, `Person`, `Room`, `Reference`, `Image` and tracks.
This catches typos and keeps exports comparable, but producers have no place for data the schema
does not model. Feedback from the pretalx exporter lists several such cases:

- the per-session "do not record" flag (schema v1 had `do_not_record`; schema2 only has recording
  settings per room);
- organiser-defined session types, which all become `OTHER`;
- public custom fields, of which only URL fields can be mapped (to `links`);
- the exporter's own name and version, and the targeted schema version, which it put into
  `generator` as `generator.plugin` and `generator.schema_version`.

Openness is inconsistent today. `generator`, `EventParticipant`, `RoomReference`,
`TrackReference`, `Conference.organizer` and `Conference.timeZone` set no `additionalProperties`
at all and so accept anything, probably by accident. `Conference.meta`, `Conference.defaults`, the
`colors` objects, `RoomFeatures` and `Location` are open on purpose. `Conference.meta` has no
description, and neither the examples nor the hub export use it.

## Decision

Already decided:

- `generator` explicitly allows additional fields (`additionalProperties: true`), so producers
  can describe themselves in more detail (e.g. plugin name and version).
- `Event`, `EventParticipant` and `Person` get an optional `meta` object
  (`"type": "object", "additionalProperties": true`), like the existing `Conference.meta`.
  `Event` and `Person` themselves stay closed.

Still open: how other objects get extended. Options:

1. **Relax the schema**: allow additional properties on the main objects (`Event`, `Person`,
   `Room`, `Conference`, …).
   Simple, but typos go unnoticed, and a producer's field can clash with a field
   added to the schema later.
2. **Prefixed extension fields**: keep `additionalProperties: false`, but allow
   properties matching a prefix via `patternProperties`, e.g. `x-pretalx-do-not-record`.
   Typos in core fields are still caught and extensions cannot clash with future core fields, but
   the extension fields end up mixed in with the core fields of each object.
3. **A `meta` object on extensible objects**, namespaced by producer, e.g.
   `"meta": {"pretalx": {"doNotRecord": true}}` on `Event`, `Person`, `Room` and `Conference`
   (redefining the unused `Conference.meta` the same way). The core objects stay closed, and
   extensions are grouped and easy to ignore or strip. Consumers have to know a producer's
   namespace to use its data.
4. **Core fields only**: no general extension point. Every needed field goes through an ADR and
   becomes part of the schema.

These can be combined. A likely combination is 3 + 4: a namespaced `meta` object for
producer-specific data, and a rule that data needed by more than one producer or consumer is
proposed as a core field (e.g. per-event recording opt-out).

## Consequences

To be written once an option is chosen. Expected topics: which objects become extensible,
naming rules for namespaces and keys, whether `meta` content may be dropped by intermediaries
(e.g. voc tooling merging schedules), how an extension gets promoted to a core field,
and the change to `generator` in beta-2.
