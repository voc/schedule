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
`democon2026`, not `democon-2026`. A sub-conference may add one suffix after a hyphen, starting
with a letter: `democon2026-workshops`.

The pattern becomes `^[a-z0-9][a-z0-9_]{2,}(-[a-z][a-z0-9_]*)?$`: lowercase letters, digits and
underscores, at least 3 characters, starting with a letter or digit, plus at most one suffix.

Producers whose own event slug does not fit (e.g. pretalx short forms with hyphens or dots)
let the organiser configure a schedule2 acronym or derive one, e.g. by removing the hyphens.

## Open questions

- Are underscores still needed? The pattern keeps them because the previous one allowed them.

## Consequences

- The schema description of `acronym` states the reason and both forms.
- Compared to the previous pattern, `democon2026-workshops` and `38c3-haecksen` become valid, while
  `democon-2026-workshops` and a leading `-` or `_` are no longer accepted. This tightens the rule
  for producers (see ADR 0004 on tightening within a channel).
- The pretalx exporter keeps its acronym setting; its documentation can point to this ADR.
