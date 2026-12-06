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
- `.github/workflows/validate.yml` only triggers on `master`, which does not exist (the default
  branch is `develop`), so the schema checks do not run on pushes or pull requests.

## Decision

Merging a pull request into a release branch publishes a schema version. A GitHub Actions
workflow does the rest, so nobody edits version strings, tags or the web server by hand.

### Branches and channels

| Branch | Channel | Version format | Example |
|--------|---------|----------------|---------|
| `develop`, `schedule2`, feature branches | work in progress | `<next>_wip` | `beta-2_wip` |
| `schedule2-beta` | beta | `beta-N` | `beta-2` |
| `schedule2-release` (later) | stable | to be decided | `1.0.0` |

On work-in-progress branches the `version` field always names the *next* version plus `_wip`.

### Release workflow

On every push to `schedule2-beta` (and later `schedule2-release`), the workflow:

1. **Validates**: checks the schema against its metaschema, validates the examples, and runs the
   schema rule tests (`pytest validator/json`). The same checks run on pull requests targeting
   these branches, so a failure blocks the merge rather than the release.
2. **Derives the version** from the schema's `version` field by removing the `_wip` suffix, and
   checks that it fits the branch's channel (e.g. `beta-N` on `schedule2-beta`).
   If a tag for that version already exists, the workflow fails: a version is published once and
   never changed.
3. **Stamps the release**: writes the final version into the `version` field (and, where the
   schema pins it, into the allowed `$schema` value) and commits that to the release branch.
4. **Tags and releases**: creates tag `schema2/<version>` and a GitHub release with the schema
   file attached. The release notes list the `feat(schema2)`/`fix(schema2)` commits since the
   previous tag.
5. **Deploys**: publishes the schema to `https://c3voc.de/schema/schedule2`, which always serves
   the latest version of the most stable channel. Each version also stays available at a
   permanent versioned location (see open questions).
6. **Opens the next cycle**: opens a pull request against `develop` that sets `version` to the
   next `_wip` value (e.g. `beta-3_wip`).

## Open questions

- How `https://c3voc.de/schema/schedule2` is deployed today, and which mechanism the workflow uses
  (push to the web server via SSH, a commit to the website repository, or GitHub Pages behind a
  proxy).
- Where older versions are served permanently: only as GitHub release assets, or also at a
  versioned URL (e.g. `https://c3voc.de/schema/schedule2/beta-2`).
- Whether a beta channel URL should serve the newest beta once a stable release exists.
- Whether `schedule2-beta` is merged from `schedule2` or from `develop`, and whether release
  commits are merged back.
- The version format for the stable channel.

## Consequences

- Every published version has a tag, a GitHub release and a fixed file, so implementers can pin
  and cite an exact version.
- Bumping the version becomes part of the workflow instead of a manual step that can be forgotten.
- The workflow needs write access to the repository (tags, releases, pull requests) and a deploy
  credential for c3voc.de stored as a repository secret.
- `validate.yml` has to trigger on `develop` and the release branches, independently of this ADR.
