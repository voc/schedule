# 0008. Slugs

- Status: Proposed
- Date: 2026-12-15
- Issue: https://github.com/voc/schedule/pull/201

## Context

Slugs are URL-friendly identifiers, used for event pages, recording file names and media.ccc.de
URLs, and to refer to tracks and rooms. The formats disagree on when a slug is required and what
it looks like:

| Format | Event slug | Pattern |
|--------|-----------|---------|
| schedule.xml (`schedule.xml.xsd`) | optional, unique within the schedule | `voc-slug-new`: `[a-z0-9_]{4,}-[a-z0-9\-_]{4,}` |
| schedule.xml (`schedule-without-person.xml.xsd`) | required | `[a-z0-9_]{3,}(-2[0-9]{3}-[a-z]+)?-[0-9]{1,6}-[a-z0-9\-_]{3,}` |
| schedule.json v1 | required (optional in the pending schema change) | `^[a-z0-9_-]+[a-z0-9]$` |
| schedule2 | optional | `Slug`: `^[a-z0-9_-]+[a-z0-9]$` |

The XSD also still defines the older `voc-slug` type (`acronym-id-title`, with a numeric event
ID in the middle), which no element uses any more.

Historically the C3VOC built event slugs as `{acronym}-{id}-{title}` (see `voc/voctoimport.py`
and the `overwrite_slug` option in `voc/schedule.py`), and the recording pipeline depended on
them. Today voctopublish can generate the slug from the title itself, so schedule.xml made
`<slug>` optional, with the note "only expose slug if it is not generated 1:1 via title slugify,
otherwise we will generate it ourselves".

Producers differ: the hub has its own slugs that appear in its event URLs, pretalx has none and
the exporter sends the submission code (e.g. `MJA8QY`, which fails the lowercase pattern), and
frab exports mixed case (`Camp2019-10386-opening_ceremony`).

For tracks, rooms and room groupings the slug is also how other objects refer to them
(`TrackReference`, `RoomReference`).

## Decision

- A slug consists of lowercase ASCII letters, digits, `-` and `_`, and does not end with `-` or
  `_`. All formats use this pattern (`^[a-z0-9_-]+[a-z0-9]$`, the schedule2 `Slug` definition).
- A slug is unique within its conference and kind of object (events, tracks, rooms), and does
  not change once the schedule is published.
- The event slug is optional in schedule.xml, schedule.json v1 and schedule2. Producers only
  send it if they have a slug of their own that does not follow 1:1 from the title, e.g. because
  it appears in their URLs. Otherwise consumers derive it from the title.
- The slug is not the primary key of an event. Consumers match events across exports by `guid`.
- Where a slug is used to refer to an object (tracks, room groupings, `TrackReference`), it stays
  required.

## Consequences

- Not breaking for producers: making the event slug optional only accepts more documents.
- Consumers that need an event slug (voctopublish, media.ccc.de imports, apps building URLs)
  must generate one when it is missing and must not rely on its format. In particular they must
  not parse an event ID out of it.
- Aligning the patterns is breaking in parts: `voc-slug-new` in the XSD is stricter (at least
  one `-` and 4 characters on each side) and would be relaxed to the shared pattern; producers
  that send uppercase slugs or pretalx codes (pretalx, frab) have to lowercase them or leave the
  slug out.
- The unused `voc-slug` type and `schedule-without-person.xml.xsd` can be removed or marked as
  deprecated.
- Open: whether derived slugs should be prefixed with the conference acronym (as
  `voc/schedule.py` does), and which slugify rules consumers use, so that independently
  derived slugs match.
