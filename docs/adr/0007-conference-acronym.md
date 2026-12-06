# 0007. Conference acronym

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`conference.acronym` uses the pattern `^[a-z0-9_-][a-z0-9_]{2,}(-2[0-9]{3}-[a-z]+)?$`.
It rejects acronyms common in pretalx, such as `democon-2026`, as well as dots and uppercase letters.
Implementers asked why it is this strict instead of allowing any URL-safe characters.

## Decision

The acronym stays strict, because C3VOC uses it in file names and paths, e.g. for recordings
and releases on media.ccc.de. A year belongs directly in the acronym without a hyphen:
`democon2026`, not `democon-2026`.

Producers whose own event slug does not fit (e.g. pretalx short forms with hyphens or dots)
let the organiser configure a schedule2 acronym or derive one, e.g. by removing the hyphens.

## Open questions

- The current pattern also allows a leading `-` or `_` and the suffix form `-2026-workshops`.
  Is that intended, or should the pattern be reduced to e.g. `^[a-z0-9]{3,}$`?
- Are underscores allowed?

## Consequences

- The schema description of `acronym` states the reason and the `democon2026` form.
- The pretalx exporter keeps its acronym setting; its documentation can point to this ADR.
