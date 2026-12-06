# 0003. Markup in descriptions

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

[ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) makes `title`, `subtitle` and
`abstract` plain text. The longer texts are a different case: event `description`, conference and
room `description`, and person `biography`. Producers already put markup in them, and
none of the schedule formats say which markup is allowed.

What producers do today:

- **hub**: stores Markdown with its own extensions (`[[page]]` links, `@user`, `#tag`,
  `!!! info` alert blocks). The schedule2 export normalises it to plain CommonMark, turning the
  extensions into ordinary links and block quotes. Raw HTML embedded in the Markdown is not
  removed on export.
- **pretalx**: stores Markdown and renders it with its own allowed-tag list. The schedule2
  exporter passes the Markdown through unchanged.
- **voc tooling** (`voc/`): copies whatever the source delivers.

Consumers include schedule frontends and apps, voctoweb/media.ccc.de and the tracker, as well as
conversion to schedule.xml. Some of them can render HTML, some only plain text. All of them have
to guard against script injection whatever format is chosen.

## Options

1. **CommonMark, no raw HTML.** Markdown per the CommonMark spec. Consumers escape or strip any
   embedded HTML. Matches what hub and pretalx already store, and still reads well as plain text
   in consumers that render nothing.
2. **CommonMark plus selected GFM extensions** (e.g. tables, strikethrough, autolinks), no raw HTML.
   Same as 1, but closer to what people write in practice.
3. **Restricted HTML**: a fixed set of tags and attributes (e.g. `p`, `br`, `ul`, `ol`, `li`,
   `a[href]`, `em`, `strong`, `code`, `pre`, `blockquote`). Easy to render in web frontends, but
   producers have to render and sanitise, and the text is hard to read in plain-text consumers.
4. **Both, declared per document or field**: e.g. a format/media-type field next to the text.
   The most flexible option, but every consumer has to support both formats.

## Decision

Open. To be decided, see the questions in the pull request or issue.

## Consequences

To be written once an option is chosen. Expected topics: which fields this covers, how
plain-text consumers (tracker, release metadata) degrade the markup, whether
`LocalizableString` values follow the same rules, the effect on schedule.xml and v1, and the
required changes in the hub and the pretalx exporter.
