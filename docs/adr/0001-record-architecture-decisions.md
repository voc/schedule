# ADR-001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

The CCC / C3VOC schedule formats are implemented by several independent producers and consumers
(e.g. pretalx, the c3hub, tracker, voctoweb, and other voc tooling). Feedback from implementers showed
that the reasons behind many schema choices (acronym pattern, state semantics, versioning, …)
are not written down anywhere, and only partly recoverable from old pull requests, meeting pads or
memories from in person discussions in the c3voc production office at Congress.

## Decision

We record significant decisions about the schedule formats and tooling as Architecture Decision
Records in `docs/adr/`, following the process described in `docs/adr/README.md`.

## Consequences

- Implementers can look up why the format is the way it is, and link to a decision.
- Changes to schema semantics should come with an ADR; small fixes (typos, descriptions that
  clarify existing behaviour) do not need one.
