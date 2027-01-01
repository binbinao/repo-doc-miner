# Add Opt-In HTML Deck and CSV Manifest Deliverables — Design Spec

> Status: approved design, ready for implementation.
> Issue tracker: GitHub issue (label `ready-for-agent`).
> Branch policy: implement on `dev`; `main` is the generated release package and must not be edited directly.

## Problem Statement

The skill currently produces a Markdown-only doc set (a topology map, developer guide, user guide, tutorial, navigation hub, and an optional pre-mining assessment). Readers who want a quick overview of the mined repository must open several long Markdown files and infer which document answers which question; learners and evaluators have no single glanceable entry point, and downstream tools or maintainers have no machine-readable inventory describing what each generated file contains. The skill's own contract has no place to declare such extras, so any addition risks drifting from the generated files.

## Solution

Add two optional, opt-in deliverables to the generated doc set, produced alongside the existing Markdown files in the default output folder (`docs/guides/`):

1. **`deck.html`** — a single self-contained HTML slide deck introducing the mined repository and its doc set: positioning, architecture/topology summary, key modules, document map, reading paths, quick start, and next steps. It needs no network access, no CDN, no Mermaid runtime, and opens directly from disk.
2. **`manifest.csv`** — a machine-readable inventory with one row per generated deliverable, recording each file's role, audience, core content, key sections, and related files.

Both are enabled by independent scaffolder flags (`--deck`, `--manifest`). With neither flag, output remains the existing set (five core Markdown files plus optional `assess.md`). The workflow, validation harness, resource-drift validator, and documentation are extended so the new files are scaffolded, filled by the agent from the same Phase 2 evidence, validated under the same strict publish gate, and listed in the skill's resource contract.

## User Stories

1. As a repository reader, I want a single self-contained HTML slide deck that introduces the mined project, so that I can understand what the repository does and where to read next without opening several long Markdown files.
2. As a repository reader, I want the deck to open offline with no external requests, so that it works in air-gapped environments and in repositories that forbid third-party runtime dependencies.
3. As a repository reader, I want the deck to summarize the architecture and topology and link to the full topology map, so that I get the big picture quickly and can dig deeper on demand.
4. As a repository reader, I want the deck to list every generated document with its audience and purpose, so that I know which file to open for my role.
5. As a repository reader, I want the deck to present recommended reading paths and a quick-start entry point, so that I can begin using or evaluating the project immediately.
6. As a repository reader, I want the deck to degrade gracefully without JavaScript and print as full slides, so that it remains usable in restricted viewers and PDF exports.
7. As a doc-set owner, I want a `manifest.csv` with one row per generated file describing its role, audience, core content, key sections, and related files, so that humans and tooling can understand the doc set without opening every file.
8. As a doc-set owner, I want the manifest to reflect only files actually generated in this run (optional assessment and deck rows appear only when those flags were used), so that the inventory never lists absent files or ghost rows.
9. As a doc-set owner, I want the manifest to include a row for itself and for the navigation hub, so that the inventory is complete and self-describing.
10. As a doc-set owner, I want the manifest to use stable English column headers and UTF-8 with RFC 4180 quoting, so that downstream scripts can parse it reliably regardless of the document language.
11. As a doc-set owner, I want the new deliverables to be opt-in via `--deck` and `--manifest`, so that existing runs without the flags keep the same file set and byte-compatible behavior for the existing files.
12. As a doc-set owner, I want the deck and manifest to honor existing conventions for project-name substitution, skip-existing behavior, and `--force`, so that Phase-1 artifacts are never clobbered and re-runs are predictable.
13. As a doc-set owner, I want `--lang` to control deck heading language using the existing bilingual ` / ` convention, so that the deck matches the language of the rest of the doc set.
14. As a doc-set owner, I want `--audience NAME` to show an audience badge and marker in the deck while leaving per-file audience values in the manifest intact, so that the deck reflects the run's orientation without corrupting the manifest schema.
15. As a doc-set owner, I want the navigation hub to mention the optional deck and manifest using the same "(only when … was used)" convention as the assessment, so that readers discover them without breaking the default hub structure.
16. As the agent executing the skill, I want deck and manifest templates with explicit placeholders and a documented outline/schema, so that I can fill both from Phase 2 evidence without inventing structure.
17. As the agent executing the skill, I want the workflow and writing-style references to define deck and manifest rules, so that I know HTML is allowed in the deck, external resources are forbidden, and CSV formatting is fixed.
18. As a maintainer, I want the Phase 5 checks and smoke harness to validate deck self-containment, CSV structure, manifest-to-files consistency, and placeholder residue with the same strict semantics as Markdown, so that broken extras fail the publish gate.
19. As a maintainer, I want pristine scaffold output (deck and manifest) to remain exempt from strict placeholder failures, so that fresh scaffolds do not break the existing strict audit.
20. As a maintainer, I want the resource-drift validator to include HTML and CSV templates and the skill resource list to mention them, so that drift stays at zero.
21. As a maintainer, I want the CI strict throwaway audit and local validation target to exercise `--deck --manifest`, so that optional deliverables are proven by the same gate as core files.
22. As a maintainer, I want the feature documented in the skill workflow, outline reference, writing-style reference, hub template, README, dev steering docs, and unreleased changelog, so that future maintainers and agents find the contract.
23. As a maintainer, I want versioning to stay at the current skill version with changes recorded under Unreleased until a release is cut, so that the release workflow and version gate remain consistent.

## Implementation Decisions

### Deliverable contract

- Output directory remains the configured `--out` path (default `docs/guides/`); new files are siblings of the Markdown deliverables.
- New deliverables are independent opt-in flags: `--deck` materializes `deck.html`, `--manifest` materializes `manifest.csv`; either can be used alone or together with `--assess`, `--audience`, `--flavor`, `--lang`, `--force`.
- Default behavior without the new flags is unchanged: the core five Markdown files plus optional assessment; the core template list does not grow.
- Both new files follow the existing skip-if-exists contract (`skipped (exists)` message, exit 0) and are overwritten only under `--force`. Missing deck or manifest template is a fatal exit-1 error matching existing missing-template behavior.
- Both files are filled by the agent in Phase 4 from Phase 2 evidence, following placeholders in the templates; no script generates their prose.

### HTML deck (`deck.html`)

- Single self-contained HTML5 document: inline CSS and minimal inline JavaScript only; no external requests, no CDN, no external fonts/images, no Mermaid runtime; any diagram is an HTML/CSS summary or optional inline SVG authored by the agent. Styling and navigation must survive being opened via `file://`.
- Fixed 8-slide skeleton covering: cover (project name, tagline, audience badge, provenance note); positioning and key facts; architecture/topology summary with link to the topology map; key modules with path references; document map (all generated files with roles and links, optional files marked "(only when … was used)"); reading paths/personas; quick start/entry points; next steps/further reading.
- Navigation supports keyboard (left/right, space, page up/down, home/end) and on-screen controls; without JavaScript all slides remain readable as a vertical scroll; print stylesheet reveals all slides.
- Placeholders follow existing placeholder families: upper-snake placeholders for project facts, `_OR_NONE`/`_OR_TODO` variants where applicable; no angle-bracket slots. `{{PROJECT_NAME}}` and the audience badge placeholder are substituted by the scaffolder.
- `--lang` applies to deck heading language: HTML title and heading elements whose line carries the bilingual ` / ` convention (right half contains CJK) are rewritten for `en` (left half kept) and `zh` (right half kept); `bilingual` leaves them unchanged; pure-English headings pass through untouched.
- `--audience NAME` inserts an audience comment at the top of the body and a visible audience badge on the cover; without the flag the badge is empty.
- `--flavor` conventions (HTML-comment blocks, `general` stripping all) apply to the deck template automatically; the initial template contains no flavor blocks.
- Self-containment validation forbids external resource references in resource-bearing attributes and CSS (`script src`, `link href`, `img src`, `iframe src`, `source src`, CSS `url(http…)`, `@import`); ordinary anchor hyperlinks to external sites are allowed.

### CSV manifest (`manifest.csv`)

- UTF-8, LF newlines, RFC 4180 quoting; header is exactly the six English columns: `file,role,audience,core_content,key_sections,related_files`.
- One row per generated deliverable. Template includes rows for all eight possible deliverables; in the manifest template, `role`, `audience`, and `related_files` are pre-filled while `core_content` and `key_sections` carry upper-snake placeholders for the agent.
- Materialization filters rows by actual generation: `assess.md` row only when assessment is requested; `deck.html` row only when the deck is requested; core five rows and the `manifest.csv` self-row are always present.
- Row set of the written manifest must equal the set of deliverable files that exist in the output directory after scaffolding; cells may be written in the document language while headers stay fixed English.
- `--lang` does not rewrite manifest content; `--audience` does not override per-row audience values; flavor block syntax is not used in CSV.
- File column values are filenames relative to the output folder; related-file values are semicolon-separated filenames.

### Scaffolder

- Add the two boolean flags and corresponding opt-in parameters to the materialization entry point, defaulting to false so existing callers and self-checks are unaffected.
- Rendering pipeline for Markdown is unchanged; deck rendering applies project-name substitution, audience badge substitution, flavor stripping, and HTML heading-language rewrite; manifest rendering parses template rows, filters optional rows by flags, and writes RFC 4180 CSV.
- Write order: core Markdown templates, optional assessment, optional deck, optional manifest.
- Output reporting distinguishes written/skipped for the new files similarly to the assessment; docstring usage and exit-code contract updated.

### Verification and drift tooling

- The smoke harness Phase 5 checks extend to the two new file types:
  - Deck: placeholder-residue and TODO-directive semantics identical to Markdown; no angle-bracket slot scan (HTML tags would false-positive); external resource-reference check fails unconditionally; pristine scaffold remains exempt under strict.
  - Manifest: parse with the standard `csv` module; exact header; every row has six fields; file values unique; row set equals deliverable files present in the audited directory; placeholder/TODO strict semantics identical to Markdown with pristine exemption.
- Pristine-scaffold recognition is extended to deck (language × audience × flavor combinations) and manifest (assessment/deck optional-row combinations) so untouched drafts stay exempt under strict.
- New harness self-checks cover: full optional materialization count and file set; each optional row combination; malformed CSV, missing row, and ghost row failures; deck external-resource failure; strict placeholder behavior for deck and manifest; deck heading language coverage.
- Existing six-file assertions and the default throwaway smoke flow remain unchanged because new deliverables are opt-in.
- The resource-drift validator scans template assets for Markdown, HTML, and CSV; the skill resource list gains entries for both templates so drift stays at zero.
- The local validation target and CI strict throwaway audit pass `--deck --manifest` so all optional deliverables run through the strict gate.

### Workflow and documentation

- Skill workflow updated in Phase 0 (optional target files), Phase 3 (deck slide outline and manifest schema), Phase 4 (scaffolder flags and writing rules), Phase 5 (validation for deck/manifest), Phase 6 (paths and row/line counts in handover), Resources (two new templates, two flags), and failure modes (external deck resources; manifest/file-set mismatch). Terminology becomes "five core Markdown files plus optional assessment, deck, and manifest"; Lite/Progressive modes unchanged.
- Outline reference adds the 8-slide deck outline and manifest column/row rules; writing-style reference adds deck and CSV rules and scopes the Markdown no-raw-HTML rule so it does not apply to the HTML deck.
- Navigation hub template intro updates to "up to eight coordinated files" and adds deck/manifest rows marked "(only when `--deck`/`--manifest` was used)" following the assessment-row convention.
- Repo README, development steering docs, and release-package docs are synced for new templates/flags/validation counts.
- Changelog gains Added entries under Unreleased; skill version remains 3.3.0 until a release is explicitly cut.

## Testing Decisions

- Good tests assert observable contract behavior of the generated deliverables and the publish gate — file set produced by flag combinations, manifest parseability and row/file-set equivalence, deck self-containment, strict vs default placeholder behavior, pristine exemption — not internal helper details.
- **Seam**: the existing smoke harness CLI is the single verification seam (self-check battery, throwaway scaffold run, and `--guides-dir --strict` publish audit). No new test framework or seam is introduced. Prior art in the repo: the harness already owns self-checks for pristine scaffold combinations, language heading coverage, bilingual H2 rewriting, flavor distinctness, version-gate behavior, and the strict throwaway audit used by CI.
- Modules exercised through that seam: the document scaffolder (via CLI in a throwaway repo and its materialization entry point used by harness self-checks), the smoke harness phase-5 checks against generated output directories, and the resource-drift validator's strict mode.
- Scenarios to cover:
  - Default run keeps the existing file set; `--deck` alone, `--manifest` alone, both flags, and combined with assessment/audience produce expected file sets and manifest rows.
  - `--lang en/zh/bilingual` rewrites deck headings correctly while leaving pure-English headings and manifest headers untouched; bilingual default is byte-stable for existing Markdown outputs.
  - Flavor stripping and audience badge behave on the deck across language/audience combinations.
  - Pristine scaffold output of deck and manifest passes strict mode; edited output with remaining placeholders fails strict and passes default.
  - Malformed CSV, missing manifest row, ghost row, and duplicate file value fail the manifest checks.
  - Deck containing an external script/link/image/stylesheets fails self-containment regardless of strict mode.
  - Strict throwaway audit with all flags passes; resource-drift validator reports zero drift after template/resource sync.
- The seam choice (single existing smoke harness CLI) is to be confirmed with the user before implementation proceeds; if confirmed, implementation extends harness self-checks and phase-5 checks rather than adding a new test entry point.

## Out of Scope

- Changing the topology generator's Markdown output or its flags.
- Converting existing Markdown deliverables into HTML beyond the new deck.
- Bundling a Mermaid runtime or any third-party library into the deck.
- Browser-based visual/screenshot regression testing of the deck.
- Localizing manifest column headers or changing CSV schema per language.
- Making deck/manifest default-on for every run.
- Changing the release workflow, branch rulesets, deploy keys, or `main` content.
- Adding new packaging/build steps or dependencies.
- User-configurable manifest columns or deck themes.

## Further Notes

- All terminology follows the repository's existing domain vocabulary: topology map, doc set/hub, audience, flavor, language modes, pristine scaffold, Phase -1 through Phase 6, release package, strict gate.
- The repository has no ADRs or glossary file; existing agreements come from the skill manifest, outline/writing-style references, template contracts, and verification gates.
- Branch model: development happens on `dev`; the release package (`main`) ships `assets/templates/*` automatically under the release allowlist, so new templates require no packaging change, but the skill resource list must be updated for drift checks to stay green.
- Release sequencing: keep `SKILL.md` version at 3.3.0 and `CHANGELOG.md` under Unreleased during implementation; when the user decides to ship, bump to 3.4.0 and publish via the manual release workflow with the matching tag.
