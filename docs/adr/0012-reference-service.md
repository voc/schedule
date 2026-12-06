# 0012. Reference service

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

`Reference.service` is an enum (`MASTODON`, `VOCTOWEB`, `PEERTUBE`, `FORGEJO`, `GITLAB`). Implementers
asked whether `MASTODON` covers the whole fediverse, and why services such as Bluesky or Pixelfed are missing.

The enum was narrowed on purpose: the first draft listed many services (Bluesky, Twitter, Instagram,
GitHub, YouTube, …); commit 7df9bb9 reduced it to software whose instances cannot be recognised by
their URL, and added the description "Only needed when the URL alone doesn't unambiguously identify
the software, e.g. a self-hosted instance."

## Decision

- `service` is only set when the URL does not already identify the service. Links to github.com,
  bsky.app, youtube.com and similar need no `service`.
- `MASTODON` means a server implementing the Mastodon-compatible API, not the fediverse in general.
- Other fediverse services are marked with the link type `ACTIVITYPUB` (and AT Protocol services with
  `ATPROTO`), without a `service`.
- New values are only added for self-hostable software whose instances cannot be recognised by URL.

## Consequences

- The descriptions of `service`, `MASTODON` and the link types `ACTIVITYPUB`/`ATPROTO` state this.
- Consumers recognise well-known services by URL, and must ignore unknown `service` values.
