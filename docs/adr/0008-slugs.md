# 0008. Slugs

- Status: Proposed
- Date: 2026-12-15
- Issue: https://github.com/voc/schedule/pull/201

## Context

Slugs are URL-friendly identifiers, used for event pages, recording file names and media.ccc.de URLs, and to refer to tracks and rooms. The formats disagree on when a slug is required and what it looks like:

| Format                                           | Event slug                                       | Pattern                                                        |
| ------------------------------------------------ | ------------------------------------------------ | -------------------------------------------------------------- |
| schedule.xml (`schedule.xml.xsd`)                | optional, unique within the schedule             | `voc-slug-new`: `[a-z0-9_]{4,}-[a-z0-9\-_]{4,}`                |
| schedule.xml (`schedule-without-person.xml.xsd`) | required                                         | `[a-z0-9_]{3,}(-2[0-9]{3}-[a-z]+)?-[0-9]{1,6}-[a-z0-9\-_]{3,}` |
| schedule.json v1                                 | required (optional in the pending schema change) | `^[a-z0-9_-]+[a-z0-9]$`                                        |
| schedule2                                        | optional                                         | `Slug`: `^[a-z0-9_-]+[a-z0-9]$`                                |

The XSD also still defines the older `voc-slug` type (`acronym-id-title`, with a numeric event ID in the middle), which no element uses any more.

Historically the C3VOC used event slugs of the form `{acronym}-{id}-{title}` built by pentabarf/frab and the recording pipeline depended on producers delivering them in the correct form. Today voctopublish can generate the slug from the title itself, so schedule.xml made `<slug>` optional, with the note "only expose slug if it is not generated 1:1 via title slugify, otherwise we will generate it ourselves".

Producers differ:

- The hub has its own slugs that appear in its event URLs,
- pretalx has no dedicated slug field (in the database),
- frab exports mixed case (`Camp2019-10386-opening_ceremony`).

In schedule2, only tracks are referenced by slug (`TrackReference`), because they have no GUID. Rooms and room groupings have a `guid`, and `RoomReference` refers to rooms by `guid`.

## Decision

- A slug consists of lowercase ASCII letters, digits, `-` and `_`, and does not start or end with `-` or `_`. All formats use this pattern (`^[a-z0-9][a-z0-9_-]*[a-z0-9]$`).
- A slug is unique within its conference and kind of object (events, tracks, rooms), and does not change once the schedule (or event) is published.
- The event slug is optional in schedule.xml, schedule.json v1 and schedule2. Producers only send it if they have a slug of their own that does not follow 1:1 from the title, e.g. because it was customized and appears in their URLs. Otherwise consumers derive it from the title.
- If a system like voctoweb needs globally unique slugs, it prefixes them with the lowercased conference `acronym`, and optionally with `code` or `id`. If the slug already begins with `{acronym}-`, e.g. for `40C3 Opening`, the prefix is not repeated: the global slug in voctoweb is then `40c3-opening`, not `40c3-40c3-opening`.
- Schedule viewers do not build URLs from the event slug themselves, but use the `url` or `links` field for that.
- The slug is not the primary key of an event. Consumers match events across exports by `guid`, or by `code` within the same conference.
- The track slug stays required, as long as `TrackReference` refers to tracks by slug. Rooms and room groupings are referenced by `guid`, not by slug.

## Consequences

- Not breaking for producers: making the event slug optional only accepts more documents.
- Consumers that need an event slug (voctopublish, media.ccc.de imports) must generate one when it is missing and must not rely on its format. In particular they must not parse an event ID out of it.
- Consumers that derive a slug from the title and need it to stay stable must derive it once, store it (e.g. by `guid`) and reuse it on later runs, because titles change.
- Aligning the patterns is breaking in parts:
  - schedule2 `Slug` and schedule.json v1 currently allow a leading `-` or `_`; the shared pattern forbids it.
  - `voc-slug-new` in the XSD differs in both directions: it requires at least one `-` and 4 characters on each side, but allows a leading `_` and a trailing `-` or `_`. The event `<slug>` switches to the shared pattern.
  - The XSD track `slug` type (`[a-z][a-z0-9-]+`) must start with a letter and forbids `_`; it switches to the shared pattern, too.
  - Producers that send uppercase slugs have to lowercase them or leave the slug out.
- The unused `voc-slug` type can be removed, and `voc-slug-new` deprecated once nothing uses it.
- Open: which slugify rules consumers use, so that independently derived slugs match.
- Open: give tracks a required `guid` and let `TrackReference` refer to it, like `RoomReference` doe!s for rooms.
