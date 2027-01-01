# Writing-Style Conventions

## Language

- Match the primary language of the repository's existing `docs/`:
  - If existing docs are in English → write in English.
  - If existing docs are in Chinese → write in Chinese.
  - If bilingual / mixed → default to the language of the user's latest query.
- Within a single document, do not mix languages mid-paragraph. Code comments inside snippets may remain in their original language.

## Tone

- Objective, instructional, second-person avoided. Prefer "Use X to do Y" over "You should use X".
- No marketing adjectives ("powerful", "amazing", "cutting-edge").
- Absolute claims ("always", "never") are acceptable only when grounded in source code.

## Code citation format

When referencing a symbol in prose, use the canonical form `path/relative/to/repo.py::Symbol` the first time it appears in a document. Subsequent mentions may drop the path.

Examples:
- First mention: ``The training loop is implemented in `src/training/loop.py::run_epoch`.``
- Later mentions: ``During `Model.train` the callbacks fire in this order ...``

## Code snippets

- Use fenced code blocks with the correct language tag (`python`, `bash`, `rust`, …).
- Keep snippets ≤ 30 lines; elide non-essential parts with `# ...` and a comment indicating what was removed.
- Preserve the original repo's import style (e.g. keep `from .core import Engine` as-is instead of a rewritten equivalent).
- Never invent function names or parameters. If unsure, verify against the source file (`grep`/read the module) before committing.

## Tables

- Use GitHub-flavored Markdown tables for:
  - enumerating class hierarchies,
  - mapping environment variables to behaviors,
  - error → cause → fix triplets,
  - comparing backends / adapters.
- Keep rows short; move long explanations into the paragraph above/below.

## ASCII diagrams

- Allowed (encouraged) for architecture overviews.
- Keep width ≤ 72 characters.
- Do not use Unicode box-drawing characters heavier than `┌ ┐ └ ┘ ─ │ ├ ┤ ┬ ┴ ┼ ▶ ◀ ▲ ▼`.

## HTML & raw markup

- Plain Markdown everywhere in the Markdown documents: no raw HTML tags, comments, or entities in generated prose.
- The single sanctioned exception in Markdown is `<br/>` **inside Mermaid node labels** (e.g. `gen_topology_py["gen_topology<br/>script"]`), because Mermaid requires it for label line breaks. It must never appear in prose, tables, or ASCII diagrams.
- **The optional `deck.html` is a standalone HTML document and is exempt from the Markdown no-raw-HTML rule.** It must be a single self-contained file: inline `<style>` and minimal inline `<script>` are allowed; external CDN scripts/styles, external fonts, remote images, iframes, or CSS `url(http…)`/`@import` are forbidden. Ordinary anchor links to external sites are allowed.
- Deck headings and `<title>` follow the bilingual convention `English / 中文` (right half CJK) so `--lang` can rewrite them; keep the slide structure from `doc_outlines.md`.
- Deck content is filled by the agent in Phase 4; the scaffolder only substitutes the project name and audience badge/marker.

## CSV manifest

- The optional `manifest.csv` is UTF-8 with LF newlines and RFC 4180 quoting; the header is exactly `file,role,audience,core_content,key_sections,related_files`.
- Keep the header in English; write cell values in the document language.
- One row per generated deliverable, including the hub and `manifest.csv` itself; optional files have rows only when generated.
- Semicolon-separate related files; quote fields containing commas, quotes, or newlines.
- Fill `core_content` and `key_sections` from Phase-2/4 evidence; never add rows for absent files or drop rows for present files.

## TODO markers

Use `> TODO(doc-miner): <short description>` as a blockquote when a piece of evidence was not found.

Rules:
- Each TODO lists the missing fact, not the proposed answer.
- Scan with `rg "TODO\(doc-miner\)"` before handover; resolve or list in the summary.

## Cross-document references

- `README.md` → links to the other core files and lists the optional `assess.md`, `deck.html`, and `manifest.csv` with "(only when … was used)" notes.
- `tutorial.md` references concrete sections of `user_guide.md` by anchor ID (Markdown auto-generates from headings).
- `developer_guide.md` references `user_guide.md` for high-level API semantics; avoids duplicating user-level how-tos.
- `deck.html` (when present) links to its sibling documents and summarizes the topology; `manifest.csv` (when present) lists the generated files and their related files.

## Section length heuristics

- A top-level section: 100–600 words + optional code block.
- Sub-section (`###`): 50–300 words.
- No section should be empty after Phase 4; if evidence is missing, insert a TODO marker.

## What to cut

- Generic ML or software-engineering tutorials that could apply to any project.
- Advertisements for the project ("the best PINN library").
- Historical anecdotes unless they explain a current design decision.
- Redundant re-statement of content already in the README (link instead).
