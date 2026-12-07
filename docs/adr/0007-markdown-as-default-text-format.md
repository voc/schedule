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
  - voctoweb renders `description` with Rails `simple_format` (sanitised HTML,
    [`show.html.haml:166`](https://github.com/voc/voctoweb/blob/12d7b76f88cadd767a7e3440494d059d153c60f1/app/views/frontend/events/show.html.haml#L166)),
    so Markdown shows up raw on media.ccc.de
    ([voc/voctoweb#403](https://github.com/voc/voctoweb/issues/403), open since 2019).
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
- Sub-variant A2: the abstract is restricted to **inline** Markdown (links, emphasis, code; no
  headings, lists or blocks), so it degrades well to one paragraph of text.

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

Open. Questions for the discussion:

1. Do we make Markdown the default for `abstract` as well (A/D), or keep ADR 0002 (B/C/E)?
2. If A: block Markdown or inline only (A2) for `abstract`?
3. Is HTML allowed anywhere (C/D), or is it always escaped or stripped?
4. Do schedule.xml and schedule.json v1 follow the same rule, or does this apply to schedule2 only?
5. Who converts Markdown to plain text for the tracker, release metadata and YouTube: the producer
   (B) or a shared consumer-side helper (A)?

## Consequences

To be written once an option is chosen. Expected follow-ups, see the task list in
[#184](https://github.com/voc/schedule/issues/184):

- schema2 ([`validator/json/schema2.json`](../../validator/json/schema2.json)): state the format
  in the `description` of the affected fields (and add the marker for D/E).
- If A or D: mark [ADR 0002](0002-title-subtitle-and-abstract-are-plain-text.md)
  `Superseded by 0007` for schedule2, and align [ADR 0003](0003-markup-in-descriptions.md)'s scope.
- If B or C: the [pretalx schedule2 exporter](https://github.com/pretalx/pretalx-exporter-schedule2)
  strips Markdown from `abstract`.
- [`schedule_json2xml.py`](../../schedule_json2xml.py) applies the rule when converting to XML,
  since that's the tracker's only input.
- voctopublish, voctoweb ([voc/voctoweb#403](https://github.com/voc/voctoweb/issues/403)) and the
  CRS tracker render or strip according to the decision.
- Examples in [`validator/json/examples/`](../../validator/json/examples) for each allowed format.
