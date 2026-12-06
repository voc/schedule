# 0011. Subtitle and abstract are required, but may be null

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`Event.subtitle` and `Event.abstract` must be present, but may be `null`, while comparable fields can
simply be left out. Implementers asked why; pretalx, for example, has no subtitle field and has to
export `"subtitle": null` for every session.

## Decision

This is intentional. Requiring the fields nudges producers and organisers to:

- keep titles short and put the rest into the subtitle, and
- write a real abstract instead of repeating the description.

A producer that has no value exports `null`, which makes the gap visible.

## Consequences

- The schema descriptions of `subtitle` and `abstract` explain this.
- Producers without a subtitle field (e.g. pretalx) are encouraged to offer one, or to split long
  titles where that is unambiguous.
- See [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) for the format of these fields.
