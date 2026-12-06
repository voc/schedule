# 0004. Publishing schema versions

- Status: Proposed
- Date: 2026-12-06
- Issue: https://github.com/voc/schedule/issues/177

## Context

Publishing `schema2.json` is a manual process today:

- Development happens on `develop`/`schedule2`, where the schema's `version` field carries a
  `_wip` suffix (e.g. `beta-2_wip`). `schedule2-beta` is at `beta-1`.
- `https://c3voc.de/schema/schedule2` is a static file (nginx) that still serves `beta-1`.
  Nothing in this repository says how or when it gets updated.
- There are no git tags or GitHub releases for schema versions. Implementers copy the schema at
  some commit (e.g. the pretalx exporter keeps a copy in its test suite) and cannot tell which
  version they have.
- Exports declare the version they target as a fragment of the schema URL in `$schema`, e.g.
  `"$schema": "https://c3voc.de/schema/schedule2#beta-2"`.
  The fragment is never sent to the server, so this URL alone cannot serve older versions.
- The media types `application/vnd.c3voc.schedule+json` (schedule2, registered 2026-12-01) and
  `application/vnd.c3voc.schedule+xml` (schedule.xml) are registered with IANA. Both cover later
  versions of their schema and have no version parameter, so the schema version is not part of
  the media type. The schedule2 registration names `https://c3voc.de/schema/schedule2` as the
  specification, points to this repository for earlier versions, and states:
  "Consumers should ignore unknown properties and unknown enum values."
- `.github/workflows/validate.yml` only triggers on `master`, which does not exist (the default
  branch is `develop`), so the schema checks do not run on pushes or pull requests.

## Decision

This process covers only the schedule2 schema (`validator/json/schema2.json`). The schedule.json
v1 schema (`validator/json/schema.json`) and the schedule.xml XSD (`validator/xsd/`) are not
versioned this way (yet); they keep being published from the development head as before.

Merging a pull request into a release branch publishes a schema version. A GitHub Actions
workflow does the rest, so nobody edits version strings, tags or the web server by hand.

### Branches and channels

| Branch | Channel | Version format | Example |
|--------|---------|----------------|---------|
| `develop`, `schedule2`, feature branches | work in progress | `<next>_wip` | `beta-2_wip` |
| `schedule2-beta` | beta | `beta-N` | `beta-2` |
| `schedule2-gamma`, `schedule2-delta`, … | next channels | `gamma-N`, `delta-N`, … | `gamma-1` |
| `schedule2-release` (later) | stable | to be decided | `1.0.0` |

On work-in-progress branches the `version` field always names the *next* version plus `_wip`.
That name also decides the target branch: a change that breaks consumers moves the work in
progress to the next channel, e.g. from `beta-3_wip` to `gamma-1_wip`.

### Compatibility within a channel

Within a channel, a new version must not break consumers that handle the earlier versions of
that channel. A change that does break them starts a new channel with its own branch,
named after the next Greek letter (`schedule2-gamma`, `schedule2-delta`, …). Each channel is
maintained on its own branch, so a consumer can stay on a channel and still get compatible updates.

Seen from a consumer, a change is breaking if a document valid under the new version
can contain something an older consumer does not expect. For example:

- removing or renaming a field, or changing its type or meaning;
- making a required field optional, or allowing `null` where it was not allowed before;
- widening a pattern or format in a way older consumers cannot parse, e.g. a new date format.

Usually not breaking for consumers:

- adding an optional field or a new enum value: consumers must ignore unknown properties and
  unknown enum values, as the IANA registration states;
- tightening a rule (a new required field, a narrower pattern), which affects producers only;
- clarifying descriptions without changing what is valid;
- widening a value space that keeps every previously valid value, such as the BCP47 language
  tags in `beta-2`, which still accept the ISO 639-1 codes of `beta-1`.

### Support window

Consumers must ignore unknown properties and unknown enum values. The Congress infrastructure supports at least the
last two versions at any time, so producers have one version of overlap to migrate.

### Release workflow

On every push to a channel branch (`schedule2-beta`, `schedule2-gamma`, …, later
`schedule2-release`), the workflow:

1. **Validates**: checks the schema against its metaschema, validates the examples, and runs the
   schema rule tests (`pytest validator/json`). The same checks run on pull requests targeting
   these branches, so a failure blocks the merge rather than the release.
2. **Derives the version** from the schema's `version` field by removing the `_wip` suffix, and
   checks that it fits the branch's channel (e.g. `beta-N` on `schedule2-beta`), so work in
   progress for the next channel cannot be released into the current one.
   If a tag for that version already exists, the workflow fails: a version is published once and
   never changed.
3. **Stamps the release**: writes the final version into the `version` field (and, where the
   schema pins it, into the allowed `$schema` value) and commits that to the release branch.
4. **Tags and releases**: creates tag `schema2/<version>` and a GitHub release with the schema
   file attached. The release notes list the `feat(schema2)`/`fix(schema2)` commits since the
   previous tag.
5. **Deploys**: publishes the schema to `https://c3voc.de/schema/schedule2`, which always serves
   the newest stable version. Until a stable version exists, it serves the newest pre-release
   (currently `beta-1`). It does not serve older versions: those are fetched from git, via their
   tag (e.g. `https://github.com/voc/schedule/blob/schema2/beta-2/validator/json/schema2.json`)
   or the GitHub release.
6. **Opens the next cycle**: opens a pull request against `develop` that sets `version` to the
   next `_wip` value (e.g. `beta-3_wip`).

## Open questions

- How `https://c3voc.de/schema/schedule2` is deployed today, and which mechanism the workflow uses
  (push to the web server via SSH, a commit to the website repository, or GitHub Pages behind a
  proxy).
- Whether the IANA registration's pointer to earlier versions (`blob/master/...`, which GitHub
  redirects to `develop`, i.e. work in progress) should point to the tags or releases once they exist.
- Whether `schedule2-beta` is merged from `schedule2` or from `develop`, and whether release
  commits are merged back.
- The version format for the stable channel.
- Whether tightening rules, which only breaks producers, is allowed within a channel.
- How breaking changes are spotted during review: a pull request checklist or label, or an automated
  diff of the schema against the channel's previous version.
- Whether "the last two versions" means versions or channels.
- Whether date-only `conference.start`/`end` (a new format for an existing field) counts as
  breaking, and so belongs in `gamma-1` instead of `beta-2`.

## Consequences

- Every published version has a tag, a GitHub release and a fixed file, so implementers can pin
  and cite an exact version.
- Bumping the version becomes part of the workflow instead of a manual step that can be forgotten.
- The workflow needs write access to the repository (tags, releases, pull requests) and a deploy
  credential for c3voc.de stored as a repository secret.
- `validate.yml` has to trigger on `develop` and the release branches, independently of this ADR.
