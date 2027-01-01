# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`repo-doc-miner` is a **Skill package** (v3.4.0) — not a library or application. It mines a *target* Git repository and generates a five-file Markdown doc set into that target's `docs/guides/`: `topology.md` (Mermaid structure map — the primary deliverable), `developer_guide.md`, `user_guide.md`, `tutorial.md`, and a `README.md` navigation hub (opt-in extras: `assess.md`, `deck.html`, `manifest.csv`).

`SKILL.md` is the entry point (eight-phase workflow: opt-in Phase -1, then Phase 0–6). There is no runtime, no package manifest, no build, no linter, no test framework. The only executable code is four stdlib-only Python scripts plus `scripts/_env.sh` (with a `Makefile` wrapping the smoke battery). Optional opt-in extras share `docs/guides/`: `assess.md` (`--assess`), a self-contained 8-slide `deck.html` (`--deck`), and a six-column `manifest.csv` (`--manifest`).

`AGENTS.md` (repo root) is the deeper companion to this file — full code-convention catalog, template contracts, verification gates, and the "Known inconsistencies to not propagate" + "Fixes already landed" ledgers. Consult it before extending either script or the templates.

## Branch model

- **`dev`** — full repository; all development and feature PRs happen here. Public-read (GitHub has no per-branch read visibility), writable only by the repository admin role: ruleset `dev protection` blocks deletion/force-push and requires PRs with the two `ci` checks for other collaborators; the admin bypass lets the owner push directly.
- **`main`** — release package only: `SKILL.md`, `LICENSE`, `README.md`, `CHANGELOG.md`, `assets/templates/`, `references/`, `scripts/` — plus `.github/workflows/ci.yml`, kept on main because branch protection requires the `ci` checks on PRs (26 files). Everything else (`AGENTS.md`, `CLAUDE.md`, `Makefile`, `docs/`, `.superpowers/`, `tools/`) is dev-only. The CI workflow runs on both `dev` and `main` and uses only shipped files, so it needs no Makefile.
- Release with `tools/release_main.sh` (or `make release-main`) from committed `dev`; it rebuilds `main`'s tree from the allowlist without touching the working tree. Add `--push` to push `dev`, push a `release/main-<dev-sha>` branch, and open a PR into `main` (`main` is protected — PR + required checks, never pushed directly).
- Or trigger the manual GitHub Actions workflow `.github/workflows/release.yml` (dev-only, `workflow_dispatch` on the default `dev` branch): Actions → "Release main" → Run workflow, or `gh workflow run release.yml --ref dev [-f tag=vX.Y.Z]`. It builds the release commit from `dev`, validates the shipped package, pushes `main` over SSH with the write deploy key in secret `RELEASE_DEPLOY_KEY`, and creates the tag + GitHub Release when `tag` matches `v<SKILL.md version>`. `main`'s ruleset `main protection` requires PRs + the two `ci` checks for humans and allows only `DeployKey` bypass (GitHub rejects GitHub Actions as a bypass actor on personal repos).

## Critical hazard

Both scripts **write files into whatever path is passed as `<repo-root>`**. Never point them at this package or any repo you do not intend to modify. Smoke-test only in a throwaway directory.

## Commands

The only real commands (run from this repo root):

```bash
# Phase 1 — mine a target repo (--out defaults to <repo-root>/docs/guides/topology.md)
python3 scripts/gen_topology.py <repo-root> --project-name "<DisplayName>" \
    [--max-edges 200] [--max-entities 500] [--dry-run] [--summary] \
    [--diff] [--diff-markdown <PATH>]

# Phase 4 — scaffold the five core doc skeletons (skips existing files; --force overwrites all core files)
# Optional extras: --assess -> assess.md, --deck -> deck.html, --manifest -> manifest.csv
python3 scripts/scaffold_docs.py <repo-root> --project-name "<DisplayName>" \
    [--out docs/guides] [--force] [--assess] [--audience NAME] \
    [--flavor {general,pinn,cli,lib,monorepo}] [--lang {bilingual,en,zh}] \
    [--deck] [--manifest]

# Phase 5 — open-gap sweep (requires rg on PATH)
rg "TODO\(doc-miner\)" <repo-root>/docs/guides
```

Exit codes: `gen_topology.py` → `0` ok / `1` bad repo root, unreadable tree, or invalid cap flag / `2` cannot write the output or `--diff-markdown` target. `scaffold_docs.py` → `0` ok (written and/or skipped) / `1` bad repo root, missing templates directory or `_audience_block.md`, unreadable audience block, or `--assess` with a missing `assess.md` template.

Safe smoke test (never run against this package):

```bash
tmp=$(mktemp -d) && git -C "$tmp" init -q
python3 scripts/gen_topology.py "$tmp" --project-name Demo
python3 scripts/scaffold_docs.py "$tmp" --project-name Demo --force
find "$tmp/docs/guides" -name '*.md' | sort
rm -rf "$tmp"
```

One-command equivalents (Makefile):

```bash
make test          # = make smoke: scripts/smoke.py full battery
make smoke-strict  # scripts/smoke.py --strict (publish gate)
make validate      # smoke + smoke-strict
make release-main  # rebuild main from dev's shipped files (tools/release_main.sh)
```

## Architecture

Files in, files out — nothing imports anything across files; **all coupling is by path string and filename contract**:

```
SKILL.md (manifest + Phase -1..6 workflow)
 ├─ Phase -1 [opt-in] references/{suitability_signals,audience_profiling,reading_path_suggestions}.md ──> <target>/docs/guides/assess.md (only with --assess)
 ├─ Phase 1  scripts/gen_topology.py ──> <target>/docs/guides/topology.md (then refined by hand)
 ├─ Phase 2  references/evidence_checklist.md + topology_method.md ──> scratch note (not a deliverable)
 ├─ Phase 3  references/doc_outlines.md ──> per-document content plan
 ├─ Phase 4  scripts/scaffold_docs.py + assets/templates/* ──> 5 core files (+ optional assess/deck/manifest), filled in place
 ├─ Phase 5  validation gates (see AGENTS.md "Testing & QA")
 └─ Phase 6  handover summary
```

Load-bearing contracts:

- `scaffold_docs.py:TEMPLATE_FILES` must match the actual filenames in `assets/templates/`.
- `gen_topology.py` emits `## 1..4` headings and `> TODO(doc-miner)` markers that `assets/templates/topology.md` and `references/topology_method.md` both assume; Mermaid lines (`graph TD` / `graph LR`) and `style` directives are contract-bearing — change them only in lockstep.
- All core templates cross-link as relative siblings — filenames are an interface. The optional `deck.html` links siblings and `manifest.csv` lists the generated files (rows filtered to the files actually generated).
- Extras validation lives in `scripts/smoke.py`: deck placeholder/TODO strict gate with pristine exemption + external-resource ban; manifest CSV parse/header/width/uniqueness/file-set checks; pristine detection and self-checks for all flag/language/audience combinations.
- **Same-directory ordering:** Phase 4's scaffolder targets the same `docs/guides/` that Phase 1 wrote `topology.md` into, so it skips existing files by default (exit 0). That skip behavior is what preserves the Phase-1 human refinement.
- **Determinism:** entity/edge emission is sorted and Mermaid node ids derive from repo-relative paths, so re-runs are byte-identical. Preserve this — reproducible diffs depend on it.
- `references/` files are phase-scoped instructions loaded on demand; `assets/templates/` are the literal Phase-4 scaffolding. `scaffold_docs.py` substitutes only `{{PROJECT_NAME}}`; every other `{{PLACEHOLDER}}` is deliberately left for the agent to fill in Phase 4.

Code conventions for `scripts/` (match the existing template exactly; full catalog in AGENTS.md): stdlib only; `from __future__ import annotations`; module docstring with `Usage:` and `Exit codes:` blocks; `main(argv: list[str] | None = None) -> int` guarded entry point; `pathlib` everywhere with explicit `encoding="utf-8"`; `@dataclass` models (`Entity`, `Edge`); `_`-prefixed private helpers; helper failures raise, `main` converts them to a stderr line + int; reads capped at `MAX_FILE_READ = 200_000` bytes with `errors="ignore"` (the scripts run against arbitrary, possibly hostile repos).

Doc-prose law (`references/writing_style.md`, applies to everything this skill generates): cite symbols as `` `path/to/file.py::Symbol` `` on first mention per document; snippets ≤ 30 lines, real APIs only; unresolved facts get `> TODO(doc-miner): ...` — never fabricate; match the target repo's docs language; no marketing adjectives.

## Testing & QA

No test framework exists — do not add one. Verification is manual and command-driven. The smoke battery is codified in `scripts/smoke.py`; run `make test` or `make smoke-strict` from the repo root instead of reproducing it by hand:

1. Smoke-test both scripts in a throwaway repo (block above). Assert: a second `gen_topology.py` run is byte-identical; the scaffolder without `--force` prints `skipped (exists)` for `topology.md` and leaves it byte-identical; with `--force` it rewrites all five core files and no `{{PROJECT_NAME}}` remains. Add `--deck`/`--manifest` to assert `deck.html` (self-contained, no external resources, language/audience behavior) and `manifest.csv` (six-column rows matching generated files) alongside `--assess`.
2. `rg "TODO\(doc-miner\)"` sweep over generated output — every remaining hit must be a known gap listed in the handover or the trailing cleanup marker.
3. Phase 5 spot-checks: 5 random snippets vs. real source signatures; every module named in the developer guide exists; the 2–3 most important topology edges verified against real manifests; Markdown/Mermaid renders.

## Completed optimization plan

The optimization plan is fully landed (v3.3.0, 2026-12-26). The three items previously deferred to v4+ — `--lang` H2 translations, the `<br/>` exemption documentation, and the `_OR_NONE` suffix documentation — all landed in the v3.3 line; the spec's `§9.3` table now records them as resolved. v3.4.0 (2027-01-01) adds the opt-in `deck.html` (`--deck`) and `manifest.csv` (`--manifest`) deliverables with smoke/CI coverage. Hard constraints in force: stdlib-only, no phase renumbering, additive template sections only.

## Repo-state notes

- `docs/guides/topology.md` is this repo's own self-mined topology — gitignored smoke output, not a source of truth.
- `.omp/` and `.worktrees/` are gitignored tooling directories, not part of the skill; `.omp/` is also skipped by the topology miner's ignore list.
- Installation is directory-copy into `.codebuddy/skills/repo-doc-miner/`; no Claude Code install path is documented despite the "Claude-Code compatible" claim.
- License: MIT © 2026 binbinao — the notice must travel with copies (templates included) in all substantial portions.
## Agent skills

### Issue tracker

Issues 存放在 GitHub Issues（binbinao/repo-doc-miner），通过 `gh` CLI 读写。See `docs/agents/issue-tracker.md`.

### Triage labels

五个 canonical triage roles 使用默认 label 字符串（needs-triage / needs-info / ready-for-agent / ready-for-human / wontfix）。See `docs/agents/triage-labels.md`.

### Domain docs

Single-context：repo 根 `GLOSSARY.md` + `docs/adr/`，由 `/domain-modeling` 懒创建。See `docs/agents/domain.md`.

### 中文输出

使用简体中文交流时，表达应自然、直接。普通叙述使用完整中文；专用概念首次出现时可附英文，后文沿用一致的中文称呼。产品名、命令、代码标识符和配置值保持原样。提问、任务和状态汇报应清楚说明实际行动与结果，不逐字直译英文，不堆砌术语。涉及状态、条件和操作时，保持含义准确。
