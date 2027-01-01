#!/usr/bin/env python3
"""Scaffold the five-file doc set for the repo-doc-miner skill.

Creates <repo-root>/<out>/ and materializes the five Markdown templates
(topology, README, developer_guide, user_guide, tutorial) from the
skill's assets/templates/ directory, with a single {{PROJECT_NAME}}
placeholder substituted. All other {{...}} placeholders are intentionally
left in place so the CodeBuddy agent can fill them during Phase 4 of the
workflow described in SKILL.md.

When --assess is passed, additionally materializes the Phase -1
``assess.md`` template into the output directory. ``assess.md`` is the
pre-mining assessment deliverable (see references/suitability_signals.md,
references/audience_profiling.md, references/reading_path_suggestions.md).

When --audience is passed, prepends the ``_audience_block.md`` fragment
(with ``{{AUDIENCE}}`` and ``{{PROJECT_NAME}}`` substituted) to the four
non-hub generated docs (topology, developer_guide, user_guide, tutorial)
and, when --assess is also set, to ``assess.md``. ``README.md`` is the hub
and is never prefixed. For the optional HTML deck, --audience inserts an
``<!-- audience: NAME -->`` marker and a cover badge instead.

When --deck is passed, additionally materializes the self-contained
``deck.html`` slide template. When --manifest is passed, additionally
materializes ``manifest.csv`` with rows filtered to the deliverables that
were actually generated in this run.

Existing template files in the output directory are left untouched unless
--force is supplied, so a Phase-1 topology.md is never clobbered.

Usage
-----
    python scripts/scaffold_docs.py <repo-root> \
        --project-name "MyProject" \
        [--out docs/guides] \
        [--force] \
        [--assess] \
        [--audience NAME] \
        [--flavor FLAVOR_NAME] \
        [--lang {bilingual,en,zh}] \
        [--deck] \
        [--manifest]

Exit codes
----------
    0  success (files written and/or skipped)
    1  repo root does not exist, the templates directory is missing,
       or --assess / --deck / --manifest is set and its template is missing
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

TEMPLATE_FILES = (
    "topology.md",
    "README.md",
    "developer_guide.md",
    "user_guide.md",
    "tutorial.md",
)

# The doc set is one hub (README.md, which already carries the audience
# table) plus four spokes. The Phase -1 audience block is prepended to the
# spokes only; the hub stays unprefixed so a re-run sees the same block.
HUB_FILE = "README.md"

# Optional deliverables materialized by their own opt-in flags.
ASSESS_FILE = "assess.md"
DECK_FILE = "deck.html"
MANIFEST_FILE = "manifest.csv"

MANIFEST_COLUMNS = (
    "file",
    "role",
    "audience",
    "core_content",
    "key_sections",
    "related_files",
)

# `<!-- flavor: NAME --> ... <!-- /flavor: NAME -->` blocks. The
# backreference ensures a close marker must repeat its open marker's name,
# so a mismatched pair is left in place rather than swallowing content.
_FLAVOR_BLOCK_RE = re.compile(
    r"<!--\s*flavor:\s*([a-z][a-z0-9_-]*)\s*-->(?P<body>.*?)"
    r"<!--\s*/flavor:\s*\1\s*-->",
    re.DOTALL,
)


def _strip_flavors(text: str, keep: str) -> str:
    """Remove flavor-tagged blocks from ``text``.

    Every ``<!-- flavor: NAME --> ... <!-- /flavor: NAME -->`` block is
    removed except those whose NAME equals ``keep``. The default flavor
    ``general`` is special: it keeps no flavor-specific prose, so every
    block is stripped.
    """
    if keep == "general":
        return _FLAVOR_BLOCK_RE.sub("", text)

    def _repl(match: re.Match) -> str:
        name = match.group(1)
        return match.group("body") if name == keep else ""

    return _FLAVOR_BLOCK_RE.sub(_repl, text)


# H1 rewrites for `--lang`. Each entry is a 3-tuple of
# (bilingual-template, english-only, chinese-only). The bilingual
# template form is the literal H1 line in the source template (with
# `{{PROJECT_NAME}}`); the other two are the rewrites. Substitution of
# `{{PROJECT_NAME}}` happens before the rewrite, so the helper
# substitutes the project name into each form.
_LANG_HEADINGS: dict[str, tuple[str, str, str]] = {
    "topology.md": (
        "# {{PROJECT_NAME}} — Repository Topology Map",
        "# {{PROJECT_NAME}} — Repository Topology Map",
        "# {{PROJECT_NAME}} — 仓库拓扑图",
    ),
    "assess.md": (
        "# {{PROJECT_NAME}} — Pre-Mining Assessment",
        "# {{PROJECT_NAME}} — Pre-Mining Assessment",
        "# {{PROJECT_NAME}} — 挖掘前评估",
    ),
    "developer_guide.md": (
        "# {{PROJECT_NAME}} 开发者文档 / Developer Guide",
        "# {{PROJECT_NAME}} Developer Guide",
        "# {{PROJECT_NAME}} 开发者文档",
    ),
    "user_guide.md": (
        "# {{PROJECT_NAME}} 用户文档 / User Guide",
        "# {{PROJECT_NAME}} User Guide",
        "# {{PROJECT_NAME}} 用户文档",
    ),
    "tutorial.md": (
        "# {{PROJECT_NAME}} 从入门到精通 / From Beginner to Expert Tutorial",
        "# {{PROJECT_NAME}} From Beginner to Expert Tutorial",
        "# {{PROJECT_NAME}} 从入门到精通",
    ),
    "README.md": (
        "# {{PROJECT_NAME}} 指南中心 / Guide Hub",
        "# {{PROJECT_NAME}} Guide Hub",
        "# {{PROJECT_NAME}} 指南中心",
    ),
}


def _rewrite_h1(text: str, lang: str, project_name: str) -> str:
    """If ``lang`` is "en" or "zh", replace the bilingual H1 with the
    english-only or chinese-only form. With "bilingual" (default), the
    text is returned unchanged.

    ``text`` has already had ``{{PROJECT_NAME}}`` substituted, so each
    mapping form is substituted the same way before matching/replacing.
    The H1 appears once per file, so at most one replacement is made.
    """
    if lang == "bilingual":
        return text
    idx = {"en": 1, "zh": 2}[lang]
    for triple in _LANG_HEADINGS.values():
        source = triple[0].replace("{{PROJECT_NAME}}", project_name)
        target = triple[idx].replace("{{PROJECT_NAME}}", project_name)
        text = text.replace(source, target, 1)
    return text


_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def _has_cjk(text: str) -> bool:
    """True when ``text`` contains at least one CJK ideograph."""
    return _CJK_RE.search(text) is not None


# Bilingual-heading convention (H2 and deeper): `## N. English / 中文`, with
# the Chinese half on the right of the LAST ` / `. Lines whose right half has
# no CJK are left untouched, so pure-English headings that contain ` / ` in
# their own text (e.g. `## 3. Choosing a backend / runtime`) pass through.
_HEADING_MARK_RE = re.compile(r"^(#{1,6}\s+)")
_TOC_ENTRY_RE = re.compile(r"^\s*-\s*Chapter\s+\d+\s*[—–-]\s+")
_HEADING_NUM_RE = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s+|Chapter\s+\d+\s*·\s+)?")


def _rewrite_h2(text: str, lang: str) -> str:
    """Rewrite bilingual H2+ headings and tutorial ToC entries for ``lang``.

    Only heading lines (``#{1,6} ``) and tutorial ToC lines (``- Chapter N —
    ...``) whose right half after the last `` / `` contains CJK are touched.
    For ``en`` the English left half is kept; for ``zh`` the left half's
    heading markers and numbering prefix (``## 19. ``, ``## Chapter 2 · ``,
    ``- Chapter 2 — ``) are preserved and joined to the Chinese half.
    ``bilingual`` is a no-op; callers only invoke this for ``en``/``zh``.
    """
    if lang == "bilingual":
        return text
    lines = text.split("\n")
    for i, line in enumerate(lines):
        idx = line.rfind(" / ")
        if idx == -1 or not _has_cjk(line[idx + 3 :]):
            continue
        is_heading = _HEADING_MARK_RE.match(line) is not None
        is_toc = _TOC_ENTRY_RE.match(line) is not None
        if not (is_heading or is_toc):
            continue
        left, right = line[:idx], line[idx + 3 :]
        if lang == "en":
            lines[i] = left
        else:
            num = ""
            if is_heading:
                body = line[len(_HEADING_MARK_RE.match(line).group(0)) :]
                num = _HEADING_NUM_RE.match(body)
                num = num.group(0) if num else ""
            prefix = _HEADING_MARK_RE.match(line).group(0) + num if is_heading \
                else _TOC_ENTRY_RE.match(line).group(0)
            lines[i] = prefix + right
    return "\n".join(lines)


_HTML_HEADING_RE = re.compile(
    r"(<(?:title|h[1-6])(?:\s[^>]*)?>)(.*?)(</(?:title|h[1-6])>)",
    re.IGNORECASE | re.DOTALL,
)


def _rewrite_html_headings(text: str, lang: str) -> str:
    """Rewrite bilingual HTML ``<title>`` and ``<h1>–<h6>`` headings.

    Follows the same convention as ``_rewrite_h2``: a heading inner text
    whose right half of the last `` / `` contains CJK is bilingual. For
    ``en`` the English left half is kept; for ``zh`` the right half is
    kept; ``bilingual`` is a no-op; pure-English headings pass through.
    """
    if lang == "bilingual":
        return text

    def _repl(match: re.Match) -> str:
        open_tag, inner, close_tag = match.group(1), match.group(2), match.group(3)
        prefix = ""
        body = inner
        if body.startswith("{{PROJECT_NAME}}"):
            prefix = "{{PROJECT_NAME}}"
            body = body[len(prefix) :]
        idx = body.rfind(" / ")
        if idx == -1 or not _has_cjk(body[idx + 3 :]):
            return match.group(0)
        if lang == "en":
            kept = prefix + body[:idx]
        else:
            lead = re.match(r"^(\s*[—–-]\s*)", body)
            kept = prefix + (lead.group(1) if lead else "") + body[idx + 3 :]
        return open_tag + kept + close_tag

    return _HTML_HEADING_RE.sub(_repl, text)


def _render_deck(
    source: str,
    project_name: str,
    audience_name: str | None,
    keep_flavor: str,
    lang: str,
) -> str:
    """Render the HTML deck template for the given options."""
    text = _strip_flavors(source, keep_flavor)
    text = _rewrite_html_headings(text, lang)
    text = text.replace("{{PROJECT_NAME}}", project_name)
    badge = f"Audience · {audience_name}" if audience_name else ""
    text = text.replace("{{AUDIENCE_BADGE}}", badge)
    if audience_name:
        marker = f"<!-- audience: {audience_name} -->"
        text = re.sub(
            r"(<body[^>]*>)",
            lambda m: m.group(1) + "\n" + marker,
            text,
            count=1,
        )
    return text


def _render_manifest(source: str, write_assess: bool, write_deck: bool) -> str:
    """Filter the manifest template rows to the deliverables written this run."""
    rows = list(csv.reader(io.StringIO(source)))
    if not rows:
        return ""
    optional = {
        ASSESS_FILE: write_assess,
        DECK_FILE: write_deck,
    }
    kept = [rows[0]]
    for row in rows[1:]:
        if not row:
            continue
        if row[0] in optional and not optional[row[0]]:
            continue
        kept.append(row)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerows(kept)
    return buf.getvalue()


def locate_templates_dir() -> Path:
    """Resolve the templates directory relative to this script's location."""
    here = Path(__file__).resolve().parent
    candidate = here.parent / "assets" / "templates"
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(
        f"Could not find templates directory at {candidate}. "
        "The skill package appears to be corrupt."
    )


def materialize(
    templates_dir: Path,
    out_dir: Path,
    project_name: str,
    force: bool,
    write_assess: bool = False,
    audience_prefix: str | None = None,
    keep_flavor: str = "general",
    lang: str = "bilingual",
    write_deck: bool = False,
    audience_name: str | None = None,
    write_manifest: bool = False,
) -> tuple[list[str], list[str]]:
    """Write the missing templates; return (written, skipped) file names.

    When ``write_assess`` is True, also materialize ``assess.md`` (the
    Phase -1 deliverable). ``assess.md`` is independent of the
    ``TEMPLATE_FILES`` list -- it only appears when the user opts in via
    ``--assess``, keeping the default behaviour unchanged.

    When ``audience_prefix`` is given, it is prepended verbatim to the four
    non-hub generated docs and to ``assess.md``; ``README.md`` (the hub) is
    never prefixed.

    ``keep_flavor`` selects which ``<!-- flavor: NAME -->`` blocks survive
    in the written files. The default ``general`` strips every flavor block
    (no flavor-specific prose is kept); any other name keeps only blocks
    tagged with that name. ``{{PROJECT_NAME}}`` substitution and the
    audience prefix are applied first, so the strip sees final text.

    ``lang`` selects the H1 heading language for the five core templates
    and the optional ``assess.md``: ``bilingual`` (default) leaves every
    H1 unchanged, ``en`` rewrites it to the English-only form, and ``zh``
    rewrites it to the Chinese-only form. H2 sections are not rewritten.
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    written: list[str] = []
    skipped: list[str] = []
    for name in TEMPLATE_FILES:
        src = templates_dir / name
        dst = out_dir / name
        if dst.exists() and not force:
            skipped.append(name)
            print(f"  skipped (exists): {dst}")
            continue
        text = src.read_text(encoding="utf-8")
        # Substitute only the project-name placeholder; all other
        # {{...}} placeholders are intentionally preserved so the
        # agent can fill them with evidence from Phase 2 of the
        # skill workflow.
        text = text.replace("{{PROJECT_NAME}}", project_name)
        if audience_prefix and name != HUB_FILE:
            text = audience_prefix + text
        text = _strip_flavors(text, keep_flavor)
        text = _rewrite_h1(text, lang, project_name)
        text = _rewrite_h2(text, lang)
        dst.write_text(text, encoding="utf-8")
        written.append(name)
        print(f"  wrote {dst}")

    if write_assess:
        assess_src = templates_dir / "assess.md"
        assess_dst = out_dir / "assess.md"
        if not assess_src.is_file():
            raise FileNotFoundError(
                f"--assess requested but {assess_src} is missing"
            )
        if assess_dst.exists() and not force:
            skipped.append("assess.md")
            print(f"  skipped (exists): {assess_dst}")
        else:
            text = assess_src.read_text(encoding="utf-8").replace(
                "{{PROJECT_NAME}}", project_name
            )
            if audience_prefix:
                text = audience_prefix + text
            text = _strip_flavors(text, keep_flavor)
            text = _rewrite_h1(text, lang, project_name)
            text = _rewrite_h2(text, lang)
            assess_dst.write_text(text, encoding="utf-8")
            written.append("assess.md")
            print(f"  wrote {assess_dst}")

    if write_deck:
        deck_src = templates_dir / DECK_FILE
        deck_dst = out_dir / DECK_FILE
        if not deck_src.is_file():
            raise FileNotFoundError(
                f"--deck requested but {deck_src} is missing"
            )
        if deck_dst.exists() and not force:
            skipped.append(DECK_FILE)
            print(f"  skipped (exists): {deck_dst}")
        else:
            source = deck_src.read_text(encoding="utf-8")
            text = _render_deck(
                source,
                project_name,
                audience_name,
                keep_flavor,
                lang,
            )
            deck_dst.write_text(text, encoding="utf-8")
            written.append(DECK_FILE)
            print(f"  wrote {deck_dst}")

    if write_manifest:
        manifest_src = templates_dir / MANIFEST_FILE
        manifest_dst = out_dir / MANIFEST_FILE
        if not manifest_src.is_file():
            raise FileNotFoundError(
                f"--manifest requested but {manifest_src} is missing"
            )
        if manifest_dst.exists() and not force:
            skipped.append(MANIFEST_FILE)
            print(f"  skipped (exists): {manifest_dst}")
        else:
            text = _render_manifest(
                manifest_src.read_text(encoding="utf-8"),
                write_assess,
                write_deck,
            )
            manifest_dst.write_text(text, encoding="utf-8")
            written.append(MANIFEST_FILE)
            print(f"  wrote {manifest_dst}")

    return written, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold the repo-doc-miner five-file doc set."
    )
    parser.add_argument(
        "repo_root",
        type=Path,
        help="Absolute or relative path to the target repository's root.",
    )
    parser.add_argument(
        "--project-name",
        required=True,
        help="Display name of the project (used to replace {{PROJECT_NAME}}).",
    )
    parser.add_argument(
        "--out",
        default="docs/guides",
        help="Output sub-directory under repo-root (default: docs/guides).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing template files in the output directory (default: skip them).",
    )
    parser.add_argument(
        "--assess",
        action="store_true",
        help="Additionally materialize the Phase -1 assess.md template. Default: off.",
    )
    parser.add_argument(
        "--audience",
        default=None,
        metavar="NAME",
        help=("Prefix each generated doc with the audience block "
              "(_audience_block.md), substituting {{AUDIENCE}}. NAME is "
              "free-form (e.g. 'contributor', 'first-time-end-user'). "
              "Default: no audience block."),
    )
    parser.add_argument(
        "--flavor",
        default="general",
        choices=["general", "pinn", "cli", "lib", "monorepo"],
        help=("Which flavor-specific template blocks to keep. "
              "Default: 'general' (strips every flavor-tagged block). "
              "See assets/templates/_flavor_strip.md for the convention. "
              "Reserved names: pinn (PINN/DeepXDE), cli (CLI tools), "
              "lib (plain libraries), monorepo (multi-language monorepos)."),
    )
    parser.add_argument(
        "--lang",
        default="bilingual",
        choices=["bilingual", "en", "zh"],
        help=("Pick the H1/H2 heading language for the 5 core templates and "
              "the optional assess.md, and the HTML title/headings of the "
              "optional deck.html. Default: 'bilingual' (leave template "
              "headings unchanged). 'en' drops the Chinese half; 'zh' keeps "
              "the Chinese half (with the heading numbering prefix). "
              "H2+ bilingual headings follow `## N. English / 中文`; "
              "pure-English headings are never rewritten."),
    )
    parser.add_argument(
        "--deck",
        action="store_true",
        help="Additionally materialize the self-contained HTML slide deck "
             "(deck.html). Default: off.",
    )
    parser.add_argument(
        "--manifest",
        action="store_true",
        help="Additionally materialize the CSV file manifest (manifest.csv). "
             "Default: off.",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    if not repo_root.is_dir():
        print(f"error: repo root does not exist: {repo_root}", file=sys.stderr)
        return 1

    out_dir = (repo_root / args.out).resolve()
    try:
        templates_dir = locate_templates_dir()
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    audience_block = templates_dir / "_audience_block.md"
    if not audience_block.is_file():
        print(f"error: audience block missing at {audience_block}; "
              "the skill package appears to be corrupt.", file=sys.stderr)
        return 1

    audience_prefix: str | None = None
    if args.audience:
        try:
            block = audience_block.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot read audience block: {exc}", file=sys.stderr)
            return 1
        audience_prefix = (block
                           .replace("{{PROJECT_NAME}}", args.project_name)
                           .replace("{{AUDIENCE}}", args.audience))

    print(f"Scaffolding docs for project '{args.project_name}'")
    print(f"  templates: {templates_dir}")
    print(f"  output:    {out_dir}")
    try:
        written, skipped = materialize(templates_dir, out_dir,
                                       args.project_name, args.force,
                                       write_assess=args.assess,
                                       audience_prefix=audience_prefix,
                                       keep_flavor=args.flavor, lang=args.lang,
                                       write_deck=args.deck,
                                       audience_name=args.audience,
                                       write_manifest=args.manifest)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Done. {len(written)} written, {len(skipped)} skipped.")
    if args.assess:
        assess_status = ("written" if "assess.md" in written
                         else "skipped" if "assess.md" in skipped
                         else "missing template")
        print(f"  assess.md: {assess_status}.")
    if args.deck:
        deck_status = ("written" if DECK_FILE in written
                       else "skipped" if DECK_FILE in skipped
                       else "missing template")
        print(f"  {DECK_FILE}: {deck_status}.")
    if args.manifest:
        manifest_status = ("written" if MANIFEST_FILE in written
                           else "skipped" if MANIFEST_FILE in skipped
                           else "missing template")
        print(f"  {MANIFEST_FILE}: {manifest_status}.")
    print("Next: fill the {{...}} placeholders per SKILL.md workflow.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
