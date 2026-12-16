# 0007. Markdown as default text format in schedule2

- Status: Proposed
- Date: 2026-12-07
- Issue: https://github.com/voc/schedule/issues/184

## Context

This ADR decides **which text fields** in schedule2 carry markup by default.
[ADR 0003](0003-markup-in-descriptions.md) decides **which markup** (CommonMark, GFM extensions,
restricted HTML) those fields allow. The two are meant to be decided together.

[ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) (Accepted) makes `title`,
`subtitle` and `abstract` plain text in all formats, mainly because the tracker writes them into
release file metadata. Since then:

- **The main producers use Markdown as their primary format.**
  - The hub stores event texts as Markdown (with its own extensions, see ADR 0003) and exports
    CommonMark.
  - pretalx stores abstract, description and biography as Markdown. The new
    [pretalx-exporter-schedule2](https://github.com/pretalx/pretalx-exporter-schedule2) plugin
    exports all three unchanged
    ([`exporters.py:344-346`](https://github.com/pretalx/pretalx-exporter-schedule2/blob/b74fafd87127262325b3e06179281a0de6984cd2/pretalx_exporter_schedule2/exporters.py#L344-L346),
    [`:474-475`](https://github.com/pretalx/pretalx-exporter-schedule2/blob/b74fafd87127262325b3e06179281a0de6984cd2/pretalx_exporter_schedule2/exporters.py#L474-L475)),
    so the first real schedule2 producer does not follow ADR 0002 today.
- **Stripping happens nowhere in practice.**
  - The CRS tracker reads only schedule.xml
    ([`Import.php:479`](https://github.com/crs-tools/tracker/blob/645f65c10b520db6a44136357d7acd0f54df7176/src/Application/Controller/Import.php#L479)).
    It copies both `abstract` and `description` unchanged into `Fahrplan.Abstract` /
    `Fahrplan.Description`
    ([`Ticket.php:101-114`](https://github.com/crs-tools/tracker/blob/645f65c10b520db6a44136357d7acd0f54df7176/src/Application/Model/Ticket.php#L101-L114),
    [`:522-529`](https://github.com/crs-tools/tracker/blob/645f65c10b520db6a44136357d7acd0f54df7176/src/Application/Model/Ticket.php#L522-L529)).
    It doesn't import speaker bios: `Fahrplan.Persons` holds names only. So schedule2 reaches the
    tracker only through the schedule2→XML conversion
    ([`schedule_json2xml.py`](../../schedule_json2xml.py)).
  - voctopublish strips HTML tags (not Markdown) for YouTube
    ([`youtube_client.py:196-203`](https://github.com/voc/voctopublish/blob/8583d39823e293ee898382ba9b19a3cd07d15a55/voctopublish/api_client/youtube_client.py#L196-L203)).
    It sends the text unchanged to voctoweb, with `<a>` tags appended
    ([`voctoweb_client.py:414-425`](https://github.com/voc/voctopublish/blob/8583d39823e293ee898382ba9b19a3cd07d15a55/voctopublish/api_client/voctoweb_client.py#L414-L425)).
  - voctoweb rendered `description` with Rails `simple_format`, so Markdown showed up raw on
    media.ccc.de ([voc/voctoweb#403](https://github.com/voc/voctoweb/issues/403), open since
    2019). Since [voc/voctoweb#987](https://github.com/voc/voctoweb/pull/987) (merged
    2026-12-07) it renders the description as Markdown, sanitised against an allowlist, with
    single line breaks kept so plain-text descriptions look as before
    ([`application_helper.rb:14-19`](https://github.com/voc/voctoweb/blob/105655155d837180d8fe718973ff79e96cb45324/app/helpers/frontend/application_helper.rb#L14-L19),
    [`show.html.haml:145`](https://github.com/voc/voctoweb/blob/105655155d837180d8fe718973ff79e96cb45324/app/views/frontend/events/show.html.haml#L145)).
  - Full analysis: [#184](https://github.com/voc/schedule/issues/184).
- **Consumers guess the format from the generator.** EventFahrplan picks HTML or Markdown
  rendering per backend type
  ([`ServerBackendType.kt`](https://github.com/EventFahrplan/EventFahrplan/blob/a4cc785e6c8eaf56cc880e256bf98e0ac68d2b71/app/src/main/java/nerd/tuxmobil/fahrplan/congress/utils/ServerBackendType.kt#L8-L17)):
  Pentabarf means HTML; frab, pretalx, wafer and openki mean Markdown. The hub isn't in the list.
  schedule2 has `generator.name`, but making consumers maintain such a table doesn't scale.
- **Plain text loses information.** A plain-text abstract flattens links, lists and emphasis
  that the author wrote. Producers have to implement a Markdown-to-text conversion, and every
  producer does it differently.

The fields in question, all [`LocalizableString`](../../validator/json/schema2.json) unless noted
(definitions in [`validator/json/schema2.json`](../../validator/json/schema2.json)):

| Field | [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) | [ADR 0003](0003-markup-in-descriptions.md) scope |
|-------|----------|----------------|
| `Event.title`, `Event.subtitle` | plain text | — |
| `Event.abstract` | plain text | — |
| `Event.description` | — | yes |
| `Person.biography` (plain `string`) | — | yes |
| `Conference.description`, `Room.description` | — | yes |

## Options

### A. Markdown in abstract and description (and biography) by default

`abstract`, `description`, `biography` and the conference and room `description` are Markdown
(flavour per ADR 0003). `title` and `subtitle` stay plain text.

- Matches what the hub and pretalx store and already export. Producers stop converting.
- Supersedes [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) for `abstract` in schedule2. schedule.xml and v1 would keep it plain, or
  follow the same rule. That needs to be decided.
- Plain-text consumers (tracker, release metadata, YouTube, `og:description`) must convert
  Markdown to text themselves. This should be one shared, documented conversion, e.g. in
  voctopublish or in `voc/`.
- Sub-variant A2: the abstract is restricted to **inline** Markdown and paragraphs (links,
  emphasis, code; no headings, lists or other blocks), so it degrades well to plain text.

### B. Markdown only in description and biography; abstract stays plain text

This is the status quo of [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) combined
with [ADR 0003](0003-markup-in-descriptions.md) option 1 or 2.

- Doesn't touch an Accepted ADR. Release metadata stays simple.
- pretalx (and possibly the hub) must strip Markdown from the abstract on export. The pretalx
  plugin doesn't do this yet.
- Consumers still have to know that the abstract and the description are different formats.

### C. Markdown and restricted HTML in description and biography; abstract stays plain text

Like B, but the long texts may also contain a fixed HTML subset
([ADR 0003](0003-markup-in-descriptions.md) option 3), either
embedded in Markdown or instead of it.

- Keeps Pentabarf-/FOSDEM-style HTML sources valid without conversion.
- Every consumer needs a Markdown renderer *and* an HTML sanitiser. Plain-text consumers have
  to strip both.

### D. Markdown by default, with an explicit format marker

Like A, but a producer may declare a different format per document or field, e.g.
`"textFormat": "text/markdown" | "text/html" | "text/plain"` on the root, or a
`{ "text": …, "format": … }` object per field ([ADR 0003](0003-markup-in-descriptions.md) option 4).

- The marker replaces the generator-name table that EventFahrplan uses today.
- It's the most flexible option, but it's also the most work for consumers, and it interacts
  with `LocalizableString` ([#170](https://github.com/voc/schedule/issues/170)).

### E. Plain text plus a separate rich field

`abstract` and `description` stay plain text. Optional `abstractMarkdown` /
`descriptionMarkdown` (or `…Html`) fields carry the rich version.

- Old consumers keep working unchanged, and new consumers pick the rich field.
- The texts are duplicated, so producers must keep both in sync. The schema gets bigger.

## Decision

Proposed: **option A2**.

- `Event.abstract` is Markdown restricted to **paragraphs and inline syntax**: emphasis, strong
  emphasis, code spans, links, autolinks and backslash escapes (CommonMark "inlines", flavour per
  [ADR 0003](0003-markup-in-descriptions.md)). Paragraphs are separated by a blank line. No
  headings, lists, block quotes, code blocks, tables or thematic breaks, no images, and no HTML.
  In the CRS tracker, only 3 of 818 Congress abstracts since 37C3 use block syntax, while about a
  quarter have several paragraphs ([data](https://github.com/voc/schedule/pull/193#issuecomment-7755104136)).
- `Event.description`, `Person.biography`, `Conference.description` and `Room.description` are
  Markdown with block syntax allowed (flavour per [ADR 0003](0003-markup-in-descriptions.md)).
- `Event.title` and `Event.subtitle` stay plain text, as in
  [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md).
- Producers SHOULD NOT emit block syntax or HTML in `abstract`. Consumers MUST NOT fail on it:
  they render it or show it as text. The JSON schema cannot check Markdown, so the rule lives in
  the field's `description`; a validator may warn.
- Plain-text consumers convert the abstract by dropping the inline markers and turning links into
  their text (optionally followed by the URL). Paragraph breaks stay blank lines, or become a
  space for single-line targets such as `og:description`. Because the abstract has only
  paragraphs and inline syntax, this conversion is well defined, unlike for lists or tables. It
  should be one shared, documented helper (e.g. in `voc/`).
- This applies to schedule2 only. ADR 0002 keeps applying to schedule.xml and schedule.json v1,
  so the schedule2→XML conversion strips the inline Markdown from `abstract`.

Why A2 over the other options:

- It matches what the hub and pretalx already store and export, without asking them to strip
  Markdown (B, C) or to duplicate texts (E).
- Restricting the abstract to paragraphs and inline syntax keeps the reason behind ADR 0002
  intact: the abstract still turns into clean plain text for release metadata, YouTube and
  `og:description`. Allowing paragraphs keeps almost all current abstracts valid.
- One fixed format per field needs no format marker (D) and no generator-name table in consumers.

Still open:

1. Is HTML allowed in the long-text fields, or always escaped or stripped? Decided in
   [ADR 0003](0003-markup-in-descriptions.md); `abstract` has no HTML under A2.
2. What do producers do with an existing abstract that has block syntax or HTML: convert it
   (e.g. flatten a list into sentences) or move it into `description`?

## Consequences

If A2 is accepted (see the task list in [#184](https://github.com/voc/schedule/issues/184)):

- schema2 ([`validator/json/schema2.json`](../../validator/json/schema2.json)): state the format in
  the `description` of `abstract` (paragraphs and inline Markdown) and of the long-text fields
  (Markdown).
- Mark [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md) `Superseded by 0007` for
  `abstract` in schedule2, and align [ADR 0003](0003-markup-in-descriptions.md)'s scope to include
  the abstract (paragraphs and inline syntax only).
- [`schedule_json2xml.py`](../../schedule_json2xml.py) strips inline Markdown from `abstract` when
  converting to XML, since that's the tracker's only input.
- The [pretalx schedule2 exporter](https://github.com/pretalx/pretalx-exporter-schedule2) and the
  hub can keep exporting the abstract unchanged, but should flatten block syntax in it.
- voctopublish renders or strips according to the field's format. voctoweb already renders
  `description` as Markdown ([voc/voctoweb#987](https://github.com/voc/voctoweb/pull/987)); no
  change needed there.
- Examples in [`validator/json/examples/`](../../validator/json/examples) with an inline-Markdown
  abstract and a block-Markdown description.
