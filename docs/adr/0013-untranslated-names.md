# 0013. Names are not translated

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

schedule2 allows texts in several languages (`LocalizableString`) for descriptions, but not for event
titles, track names, room names or break titles. pretalx allows translations for these, and its
exporter can only export the default language.

## Decision

Event titles and track names are not translated, by design, just like the names of people. They work
as names: the same title appears in the schedule, on screens, in recordings and on media.ccc.de.

Break titles and room names are different, because they are generic labels ("Lunch", "Saal 1")
rather than names. They are to become translatable (`LocalizableString`) in a future release. That
widens their type, so under ADR 0004 it belongs in a new channel; tracked in
https://github.com/voc/schedule/issues/189.

## Consequences

- Producers export titles and track names in the conference's main language, or in the language the
  submitter used.
- The pretalx exporter's behaviour (default language only) matches this decision.
