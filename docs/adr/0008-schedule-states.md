# 0008. Schedule states

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`schedule.state` can be `DRAFT`, `PUBLISHED` or `ARCHIVED`, but the schema does not say what these
states mean. The pretalx exporter uses `ARCHIVED` for a schedule release that is no longer the latest one.

## Decision

- `DRAFT`: the schedule is still pre-release, e.g. it only contains submissions and scheduling has
  not been done yet. Consumers must expect any change.
- `PUBLISHED`: the schedule has been released and is in use. It can still change (new versions,
  moved or cancelled events) until the conference is over.
- `ARCHIVED`: the conference is over and the schedule will not change any more.

`ARCHIVED` describes the conference, not a superseded release: an older release of a running
conference is still `PUBLISHED`.

## Open questions

- The meaning of `PUBLISHED` above is inferred from the other two states; please confirm.
- Does the hub or C3VOC tooling rely on any state when deciding what to import?

## Consequences

- The schema gets descriptions for each state.
- The pretalx exporter has to stop using `ARCHIVED` for superseded releases and use it only once the
  conference is over.
