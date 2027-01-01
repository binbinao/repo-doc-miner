# Changelog

All notable changes to `repo-doc-miner` are documented in this file. Versions follow [Semantic Versioning](https://semver.org/).

## [3.4.0] — 2027-01-01

### Added

- Opt-in HTML deck deliverable: `--deck` materializes a self-contained 8-slide `assets/templates/deck.html` into the doc-set folder (inline CSS/JS, zero external resources, no Mermaid runtime). Deck headings follow the bilingual convention and honor `--lang`, `--audience` adds a cover badge and `<!-- audience: NAME -->` marker, and `--flavor` comment blocks apply.
- Opt-in CSV manifest deliverable: `--manifest` materializes `assets/templates/manifest.csv` (UTF-8, RFC 4180, fixed six-column header `file,role,audience,core_content,key_sections,related_files`). Optional `assess.md` and `deck.html` rows are filtered to the files actually generated; `manifest.csv` always includes the hub and its own row.
- Smoke harness registers `deck.html` and `manifest.csv` deliverables: deck placeholder/TODO strict gate with pristine exemption, external-resource self-containment failures, CSV parse/header/width/uniqueness/file-set checks, pristine detection for both, and self-checks for scaffold combinations, language/audience invariants, and negative cases.
- Resource-drift validator scans HTML/CSV templates; `SKILL.md` Resources, `doc_outlines`, `writing_style`, the navigation hub template, repo README, and maintainer docs document the new flags, templates, outlines, and validation rules.
- CI strict throwaway audit and `make smoke-strict` scaffold with `--deck --manifest`, assert both optional deliverables exist after scaffolding, and exercise the CLI contract in smoke self-checks (`--deck`/`--manifest` file isolation, 7-file combined output, strict audit coverage, skip-if-exists, `--force` overwrite, missing-template exit 1).

### Changed

- Repository split into `dev` (full repository, now the default GitHub branch) and `main` (release package): `main` now ships only `SKILL.md`, `LICENSE`, `README.md`, `CHANGELOG.md`, `assets/templates/`, `references/`, and `scripts/`, plus `.github/workflows/ci.yml` (kept on `main` because branch protection requires the `ci` checks on PRs; the workflow uses only shipped files). Development-only files (`AGENTS.md`, `CLAUDE.md`, `Makefile`, `docs/`, `.superpowers/`, `tools/`) stay on `dev`. `tools/release_main.sh` (dev-only) rebuilds `main` from the shipped files at release time.
- Manual release workflow `.github/workflows/release.yml` (dev-only, `workflow_dispatch`, triggered from Actions → "Release main" or `gh workflow run release.yml --ref dev`): rebuilds the release commit from `dev`, validates the shipped package, pushes `main` through the write deploy key stored in the `RELEASE_DEPLOY_KEY` secret (the `main protection` ruleset requires PRs + the two `ci` checks for humans and allows only `DeployKey` bypass), and — when the optional `tag` input (`v<SKILL.md version>`) is supplied — creates the git tag and GitHub Release on the released `main` commit.

## [3.3.0] — 2026-12-26

### Added

- `--lang` now rewrites H2+ headings, not just H1s. Every H2+ heading in the five core templates + `assess.md` follows the bilingual `## N. English / 中文` convention; `scaffold_docs.py::_rewrite_h2` rewrites headings and tutorial ToC entries for `--lang en`/`zh` via CJK detection, so pure-English headings with internal ` / ` (e.g. `## 3. Choosing a backend / runtime`) pass through untouched. `gen_topology.py` gains its own `--lang {bilingual,en,zh}` flag (default `bilingual`) so Phase-1 topology output matches Phase-4 heading language.
- The `<br/>` exemption is now documented: `references/writing_style.md` gains an "HTML & raw markup" section (the only sanctioned raw-HTML construct is `<br/>` inside Mermaid node labels), and `topology.md` §1 notes the exemption.
- `references/audience_profiling.md` documents the `_OR_NONE` placeholder suffix (fill with the literal word `None` when the signal is absent), matching `assess.md`'s `{{SECONDARY_AUDIENCE_OR_NONE}}` usage.
- `tutorial.md` gains flavor-specific chapter sets: `cli` (chapters 2–5: first command, common workflows, configuration & scripting, extending & automating), `lib` (chapters 2–5: first import, core objects & lifecycle, errors & edge cases, extending & integrating), and `monorepo` (chapters 2–5: repository tour, building & running locally, cross-package workflows, contributing across packages). Chapters ship as `<!-- flavor: … -->` blocks (body + ToC entries), so non-PINN repos no longer get a one-chapter tutorial.
- `references/doc_outlines.md` tutorial section, `_flavor_strip.md` shipped-block table, and the `SKILL.md` `--flavor` span description synced to match.

## [3.2.0] — 2026-12-26

### Changed

- PINN-shaped template sections are now `<!-- flavor: pinn -->` blocks and appear only under `--flavor pinn`: `developer_guide.md` §7–§14, `user_guide.md` §6–§14 + §17 + §22, `tutorial.md` chapters 2–10 (body + ToC entries). The default `--flavor general` output therefore loses these sections — an intentional break of the v3.1.0 byte-identical default. Non-PINN flavors keep the flavor-neutral skeleton (developer guide §1–§6 + §15–§19; user guide §1–§5 + §15–§16 + §18–§21 + §23; tutorial Chapter 1 only).
- `assets/templates/_flavor_strip.md` shipped-block table, `references/doc_outlines.md` flavor annotations, `SKILL.md` `--flavor` description, and the DeepXDE-flavored examples in `references/writing_style.md` synced to match.

### Fixed

- `scaffold_docs.py --assess` with a missing `assets/templates/assess.md` now exits 1 (was: error to stderr, exit 0), aligning with the other missing-template paths.
- `scripts/check_resources.py` no longer excludes `scripts/smoke.py` from the disk scan — `SKILL.md` lists it under `## Resources`, restoring the zero-INFO drift report.
- `CLAUDE.md` stale sections rewritten to match v3.1.0: the "Ongoing work — planned but NOT implemented" section (which claimed the plan was 0/52 done) is replaced by a v4+ deferred-work pointer; `## Commands` now documents `--assess`/`--audience`/`--flavor`/`--lang` and `--dry-run`/`--summary`; the script inventory is corrected.
- Spec §9.3 Open Decisions rewritten: 4 decisions marked resolved, 3 v4+ deferred items listed explicitly.

## [3.1.0] — 2026-12-19

Completes the `--lang` and `--flavor` scaffolder contracts that shipped as partial implementations in the v3 line, and makes their template output genuinely flavor-specific.

### Added

- `--flavor` now has real template content (PR #8): the five supported values (`general`, `pinn`, `cli`, `lib`, `monorepo`) produce mutually distinct `developer_guide.md` files.
  - `cli` adds the command-line execution path and command contract.
  - `lib` adds the public API contract.
  - `monorepo` adds package boundaries.
  - The former `backend` block is merged into `pinn`, which now covers backend interfaces, AD entry points, and the backend test matrix.
- `assets/templates/_flavor_strip.md`, `SKILL.md`, and `README.md` now describe `--flavor` as an implemented contract rather than a future flag or no-op marker.

### Changed

- `--lang` now covers the H1 headings of `topology.md` and `assess.md` in addition to the five core templates (PR #7).
- Version references in `AGENTS.md` and `CLAUDE.md` are aligned with the current release (`v3.1.0`).

### Fixed

- `materialize()` previously never called `_rewrite_h1` for `assess.md`, so `--lang en` and `--lang zh` silently left its H1 bilingual. The rewrite now applies to the optional assessment deliverable too.

### Validation

- `--lang bilingual` (the default) remains byte-identical to the previous output.
- `--flavor general` (the default) remains byte-identical to the previous output.
- `scripts/smoke.py` checks that every flavor produces a distinct, strict-mode-clean `developer_guide.md` and that the language modes cover all generated H1s.

### Known limitations

- `monorepo` currently has a flavor block only in `developer_guide.md`; in `user_guide.md`, `general` and `monorepo` produce the same output.
- `--lang` rewrites H1 headings only; H2 headings and body prose are not translated.

## [3.0.0] — 2026-11-28

Aligns this changelog with the `SKILL.md` frontmatter version (`3.0.0` since the v3 line of 2026-10-11; the `[1.x]` entries below were the SDD optimization line's internal track, and from here on the two counters are one). This entry records the work that landed on `main` while the SDD line was in flight, plus the merge (PR #3) that brought the two lines together.

### Added

- **Persona coverage** (spec §8, PR #1): novice- and evaluator-facing sections across the template set.
  - `assets/templates/user_guide.md` 20 → 23 sections: §1 one-sentence pitch + non-goals, §18.1 error-triage table, §19 Glossary, §20 Getting help, §21 Common pitfalls (old §19/§20 → §22/§23; cross-references updated).
  - `assets/templates/developer_guide.md` 15 → 19 sections: §2 repo-vitality rows, §4.1 entry-point map, §16 Test map, §17 Release & compatibility, §18 Dependency risk, §19 Quality & debt signals.
  - `assets/templates/README.md` persona routing table ("You are … → Start with …").
  - `references/evidence_checklist.md` matching evidence rows (tests layout, CHANGELOG, git vitality, TODO/FIXME hotspots, SUPPORT/SECURITY, entry-point files) and Phase 2 scratch-note facts.
  - `references/doc_outlines.md` synced to the 23-/19-section schemas.
  - `SKILL.md` Phase 4 "persona sections are mandatory content" rule.
- **Workflow Variants** (PR #2, pulled forward from spec §6.1 C12 ahead of Phase 2): Full (default) / Lite (topology only) / Progressive (topology → decide → continue); Phase 0 states the mode, Phase 6 reports it.
- `CLAUDE.md` — repo instructions for Claude Code instances working on this package.

### Changed

- **Merged the SDD optimization line into main (PR #3):** `SKILL.md` now carries exactly one `## Workflow Variants` section — the SDD line added it in [1.3.0] and main pulled it forward in parallel; the resolved section keeps the SDD line's Full/Lite/Progressive + when-to-skip structure and folds in the pull-forward's substance sizing, scaffolder rules, and Phase 0/6 reporting. `AGENTS.md` Key Directories unioned to list `scripts/smoke.py`, `scripts/check_resources.py`, `scripts/_env.sh`, `references/edge_refinement.md`, and `assets/templates/_flavor_strip.md`; the landed ledger records the SDD Phase 1–7 paragraphs plus a Persona Coverage (2026-11-26) entry.
- Spec §9 subsections renumbered `8.1/8.2/8.3` → `9.1/9.2/9.3` (collateral of the §8 Persona Coverage insertion); 27 stale `§8.3 Open Decisions` references updated to `§9.3` across `AGENTS.md` and the phase 3–7 plans.

### Fixed

- `assets/templates/user_guide.md` §23 (Further reading) now points support questions at §20 (Getting help) instead of duplicating the channel list.

**Validation:** `scripts/smoke.py` exits 0; `gen_topology.py` double-run byte-identical; `scaffold_docs.py` skip-by-default confirmed on a throwaway repo.

## [1.4.0] — 2026-10-11

### Added
- `scaffold_docs.py --flavor FLAVOR_NAME` flag (default `general`) which strips `<!-- flavor: NAME --> ... <!-- /flavor: NAME -->` blocks from the 5 core templates + `assess.md`, wiring up the `_flavor_strip.md` contract that was a no-op marker through v1.3.0. (Spec C1/C7.)
- `assets/templates/developer_guide.md` §6 now contains a demonstrative `<!-- flavor: backend -->` block so the stripper has a real block to remove.
- `scripts/smoke.py --guides-dir PATH` flag — the `--strict` audit is now meaningful against a real `docs/guides/` directory (previously structurally unreachable on the throwaway scaffold). Closes Phase 2 R3.
- `Makefile` — top-level `make test` / `make smoke` / `make smoke-strict` / `make clean` / `make help` targets for downstream users.
- `CHANGELOG.md` — this file.
- `scripts/check_resources.py` — stdlib-only validator confirming the `## Resources` section in `SKILL.md` lists every file under `assets/templates/`, `references/`, and `scripts/`.

### Changed
- `references/suitability_signals.md` removed the legacy `.github/CODEOWNERS`-based archived-detection (the script doesn't read CODEOWNERS).
- `assets/templates/topology.md` removed the 17 legacy `<angle-bracket>` slots that the script never produced (the 5 core templates now ship slot-free).
- `references/evidence_checklist.md` opens with a "Tool vs. expectation" callout (C10) and the "Python ML" row is de-PINN-ified.
- `SKILL.md` and `README.md` frontmatter / title bumped from v2 to v3; `README.md` Contents tree now lists all 7 templates, 8 references, 4 scripts.

### Fixed
- `gen_topology.py`: the `--max-entities` cap warning now prints only under `--verbose` (the `--max-edges` cap was always correct; the two now behave consistently). C5 polish.
- `references/reading_path_suggestions.md`: the `\\`Phase -1\\` escaped-backtick pattern is now plain inline code (CommonMark backslash escapes do not apply inside code spans). RES-1 closure.

#### Release notes (2026-10-11)

The v1.4.0 release closes the spec's three original phases and adds two follow-up items:

- **Spec items closed:** Phase -1 Pre-Mining Assessment (`--assess`, `--audience`); reliability (codified `smoke.py`, Workflow Variants, 12 failure modes); generalisation (`--dry-run`/`--summary`, de-PINN'd evidence checklist, 17 legacy `<angle-bracket>` slots removed from `topology.md`).
- **Follow-ups wired in:** `--flavor {general,pinn,cli,lib,monorepo}` scaffolder flag; `--guides-dir PATH` smoke flag (closes Phase 2 R3); `--lang {bilingual,en,zh}` flag (closes spec §7.2).
- **Production readiness:** `Makefile` (5 targets); `CHANGELOG.md` (this file); `scripts/check_resources.py` (SKILL.md Resources drift detector).
- **Validation:** end-to-end runs against `tiangolo/fastapi` and `pallets/flask` both pass (`make validate` exits 0; `smoke.py --strict --guides-dir` exits 0 against both scaffolded outputs).
- **Shipped under MIT, no third-party dependencies.** Install it by copying the directory to `.codebuddy/skills/repo-doc-miner/` or `.claude/skills/repo-doc-miner/` (project-scoped), or to `~/.codebuddy/skills/repo-doc-miner/` or `~/.claude/skills/repo-doc-miner/` (user-scoped); the scripts are pure stdlib and require no package installation.

## [1.3.0] — 2026-10-11

### Added
- Phase -1 Pre-Mining Assessment stage: `references/suitability_signals.md`, `references/audience_profiling.md`, `references/reading_path_suggestions.md`, `assets/templates/assess.md`, `assets/templates/_audience_block.md`.
- `scaffold_docs.py --assess` and `--audience NAME` flags.
- `SKILL.md` `### Phase -1` section + `## Prerequisites` table.
- `## Workflow Variants` section in `SKILL.md` (Full / Lite / Progressive modes).
- `references/edge_refinement.md` (Phase 2).
- `scripts/smoke.py` (Phase 2).
- `scripts/_env.sh` (Phase 3).
- `assets/templates/_flavor_strip.md` (Phase 3 marker file).
- `gen_topology.py --dry-run` and `--summary` flags (Phase 3).
- Failure-Modes list grown from 6 to 12 entries (Phase 2).

### Changed
- `SKILL.md` phase numbering: now `Phase -1 → Phase 0–6` (the additive `Phase -1` prefix keeps `Phase 0–6` references stable).

## [1.2.0] — 2026-10-11

### Added
- First release of the v2 topology-first workflow.
- `scripts/gen_topology.py` (entity + edge detection, Mermaid rendering).
- `scripts/scaffold_docs.py` (5-template materializer with `{{PROJECT_NAME}}` substitution).
- 5 core templates (`topology.md`, `developer_guide.md`, `user_guide.md`, `tutorial.md`, `README.md`).
- 4 references (`topology_method.md`, `doc_outlines.md`, `evidence_checklist.md`, `writing_style.md`).
- `SKILL.md` seven-phase workflow (Phase 0–6).
- AGENTS.md "safe smoke test" bash block.

## [1.1.0] — 2026-10-11

### Added
- v1.0 / v1.1 changelog entries were retroactive; the original v1 (DeepXDE-shaped) shipped with one batch of templates and a different workflow.

## [1.0.0] — earlier

Initial release. v1 (pre-topology) was a flat file scanner that produced three documents. v2 (this repo's reason for being) is the topology-first rewrite.
