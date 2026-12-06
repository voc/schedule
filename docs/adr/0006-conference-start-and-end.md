# 0006. Conference start and end

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

schedule2 requires `conference.start` and `conference.end` as `date-time`, but does not say what
they mean. Implementers have read them differently: the examples use the start of the first and the
end of the last session, while the pretalx exporter writes the day boundaries.

The hub defines its conference start and end as the "point in time this conference starts
(opening)" and "… ends (closing)", and exports them as they are (in UTC, while event times use
the conference time zone). Its conference schedule export leaves out events outside this span,
except official events within the first and last conference day; per-assembly schedules
include them.

schedule.json v1 allowed a `date` or a `date-time` (written as `$oneOf`, which is not a JSON
Schema keyword, so any string passes).
Some producers, e.g. pretalx, only store the conference dates, not times.

## Decision

- `conference.start` is the beginning of the opening, and `conference.end` is the end of the
  closing.
- Both are full datetimes with a UTC offset or `Z` (e.g. `2025-12-27T10:30:00+01:00`); dates
  without a time and times without an offset are not allowed.
- Events may lie outside this span, e.g. build-up meetings before the opening or a lounge after
  the closing. Day boundaries are given in `conference.days[]`, not here.
- Producers that do not know the opening and closing times use the start of the first event and
  the end of the last event instead.

## Consequences

- The schema descriptions of `conference.start` and `conference.end` should state this meaning.
- The pretalx exporter has to switch from day boundaries to the start of the first and the end of
  the last event, unless an opening and closing time is configured.
- Consumers must not assume that every event lies between `conference.start` and `conference.end`.
- schedule2 does not accept date-only values, unlike schedule.json v1. Converters from v1 have
  to derive a datetime from the events.
- `"format": "date-time"` already requires the offset (RFC 3339), but checking `format` is
  optional, and e.g. Python `jsonschema` skips it unless `rfc3339-validator` is installed.
  All schedule2 datetimes therefore use a shared `DateTime` definition whose `pattern` requires
  seconds and an offset or `Z`, and does not allow fractions of a second for now.
