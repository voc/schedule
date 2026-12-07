# 0002. Event title, subtitle and abstract are plain text

- Status: Accepted
- Date: 2026-12-06 (records an earlier decision from around 2015?)
- Issue: https://github.com/voc/schedule/issues/177

## Context

Event titles, subtitles and abstracts are not only shown in schedule frontends. The C3VOC tracker also
writes them into the metadata of the final release files (e.g. the MP4 container), which are then
published on media.ccc.de and other platforms. Container metadata has no notion of markup,
so any Markdown or HTML in these fields ends up verbatim in the released files.

Some producers store these texts as markup. pretalx, for example, stores the abstract as Markdown,
and Markdown renderers are inconsistent anyway.

## Decision

In all schedule formats (schedule.xml, schedule.json v1 and schedule2), the event `title`,
`subtitle` and `abstract` are plain text. The subtitle is semantically part of the title,
so it follows the same rules:

- no Markdown, HTML or other markup, and no escaped markup;
- line breaks are allowed in `abstract`;
- consumers display these fields as plain text and do not interpret markup in them.

Producers whose source data contains markup convert it to plain text when exporting.

This ADR does not cover `description`.

## Consequences

- The tracker can write `title`, `subtitle` and `abstract` into release metadata as they are.
- Producers with markup sources (e.g. the pretalx schedule2 exporter) have to strip the markup
  from the abstract instead of exporting the Markdown.
- The schema descriptions of `title`, `subtitle` and `abstract` should state this, so implementers find it
  without reading the ADR.
