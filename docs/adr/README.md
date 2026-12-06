# Architecture Decision Records

This folder records decisions about the schedule formats (mainly `validator/json/schema2.json`)
and the tooling in this repository: what was decided, why, and what follows from it.
They are meant for implementers of producers and consumers (pretalx, hub, frab, …) as much as for maintainers.

## Process

1. Copy [`template.md`](template.md) to `NNNN-short-title.md`, using the next free number.
2. Start with status `Proposed` and open a pull request; discussion happens there or in the linked issue.
3. Once agreed, set the status to `Accepted` and merge.
4. Accepted ADRs are not rewritten. If a decision changes, write a new ADR and mark the old one
   `Superseded by NNNN`.

## Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-title-subtitle-and-abstract-are-plain-text.md) | Event title, subtitle and abstract are plain text | Accepted |
| [0003](0003-markup-in-descriptions.md) | Markup in descriptions | Proposed |
| [0004](0004-publishing-schema-versions.md) | Publishing schema versions | Proposed |
| [0005](0005-extensibility.md) | Extensibility of schedule2 | Proposed |
| [0006](0006-conference-start-and-end.md) | Conference start and end | Proposed |
| [0007](0007-conference-acronym.md) | Conference acronym | Proposed |
| [0008](0008-schedule-states.md) | Schedule states | Proposed |
| [0009](0009-event-order.md) | Order of events | Proposed |
| [0010](0010-meta-events-without-room.md) | Meta events without a room | Proposed |
| [0011](0011-required-nullable-subtitle-and-abstract.md) | Subtitle and abstract are required, but may be null | Proposed |
| [0012](0012-reference-service.md) | Reference service | Proposed |
| [0013](0013-untranslated-names.md) | Names are not translated | Proposed |
| [0014](0014-event-types.md) | Event types | Proposed |
