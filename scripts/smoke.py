#!/usr/bin/env python3
"""Codified smoke test + Phase-5 checks for the repo-doc-miner skill.

This script exists because the AGENTS.md "Verification gates" section
contains a bash block (the "safe smoke test") that is meant to be run
manually after every change to `scripts/`. It is easy to skip; harder to
notice when it has drifted. This file makes it a single command and
adds Phase-5 checks (Mermaid fences, placeholder residue) that the manual
block does not cover. Relative-link checking is part of the manual Phase-5
sweep (`SKILL.md`), not of this script.

Usage
-----
    python scripts/smoke.py                # run the full battery
    python scripts/smoke.py --check-only    # skip the Phase-4 scaffolder step
    python scripts/smoke.py --strict        # full Phase-5 publish gate
    python scripts/smoke.py --keep-tmp      # leave the throwaway dir behind

Policy
------
The placeholder checks have two tiers. The scaffolder contract always
applies: the placeholders `scaffold_docs.py` substitutes itself
(`{{PROJECT_NAME}}`, `{{AUDIENCE}}`, `{{AUDIENCE_BADGE}}`) must not
survive. Every other
`{{...}}` placeholder and every `<...>` slot is filled in by hand during
Phase 4 / Phase 3, so it is reported as `[INFO]` and only fails under
`--strict`. Placeholder names may contain digits (`{{ALIAS_1}}`,
`{{CH10_CUSTOM_CB}}`); lowercase names are not placeholders.

Under `--strict`, a file is publish-ready when it has no real
`TODO(doc-miner)` marker other than a template placeholder-sweep reminder.
The reminder therefore cannot hide residue. Two narrow exemptions keep a
fresh scaffold green: (1) a file byte-identical to output produced by the
current scaffolder is still an untouched draft, and (2) any other real
`TODO(doc-miner)` marker means the file explicitly records unresolved work.
As soon as an otherwise publish-ready file is edited, every remaining
uppercase/digit/underscore placeholder is reported and fails the check.

A real TODO directive is a line whose TODO marker is followed by a colon;
a bare `TODO(doc-miner)` mention is documentation, not a directive. Lines
inside fenced code blocks are examples, not directives either. Under
`--strict`, a file exempted by real directives emits a warning that names
the file and the number of placeholders skipped, so the exemption is never
silent.

`--check-only` runs only the `gen_topology.py` step — that step still
writes `topology.md` into the throwaway directory; only the Phase-4
scaffolder is skipped.

Exit codes
----------
    0  every check passed
    1  one or more checks failed (printed to stderr)
    2  invocation error (bad args, scripts not on PATH, etc.)
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parent

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import scaffold_docs

# Sanity: the Phase 3 + Phase 4 auxiliary files must exist.
for _aux_path in (
    REPO / "scripts" / "_env.sh",
    REPO / "assets" / "templates" / "_flavor_strip.md",
):
    if not _aux_path.is_file():
        print(f"error: required file missing: {_aux_path}", file=sys.stderr)
        raise SystemExit(2)

# The placeholders `scaffold_docs.py` substitutes itself, in the exact
# braced shape the residue scan finds. Anything else in `{{...}}` is filled
# in by the agent during Phase 4 and is expected to survive scaffolding
# untouched. Membership is exact so that e.g. `{{PRIMARY_AUDIENCE}}` (from
# `assets/templates/assess.md`) is not mistaken for `{{AUDIENCE}}`.
SCAFFOLDER_PLACEHOLDERS = frozenset(
    {"{{PROJECT_NAME}}", "{{AUDIENCE}}", "{{AUDIENCE_BADGE}}"}
)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
TODO_MARKER = "TODO(doc-miner)"
TODO_DIRECTIVE_RE = re.compile(
    r"^\s*(?:[-*]\s*)?>?\s*TODO\(doc-miner\):", re.MULTILINE
)
PLACEHOLDER_SWEEP_RE = re.compile(
    r"^\s*>\s*TODO\(doc-miner\):\s*(?:no|remove any) remaining "
    r".*placeholders before publishing\.",
    re.MULTILINE,
)


def _outside_fenced_code(text: str) -> str:
    """Return ``text`` with fenced code-block lines replaced by blanks."""
    lines: list[str] = []
    open_run = 0
    for line in text.splitlines():
        stripped = line.lstrip()
        run = len(stripped) - len(stripped.lstrip("`"))
        is_fence = stripped.startswith("```")
        if open_run:
            lines.append("")
            if is_fence and run >= open_run and not stripped[run:].strip():
                open_run = 0
            continue
        if is_fence:
            open_run = run
            lines.append("")
            continue
        lines.append(line)
    return "\n".join(lines)


def _print(check: str, ok: bool, detail: str = "") -> None:
    marker = "OK  " if ok else "FAIL"
    line = f"[{marker}] {check}"
    if detail:
        line += f"  -- {detail}"
    print(line)


def _fence_problems(text: str) -> list[str]:
    """Describe every unbalanced fenced code block in ``text``.

    Tracks the open fence (backtick-run length + info string) instead of
    toggling a boolean, so a fence that opens while another block is still
    open — an unclosed ```mermaid followed by ```bash, say — is reported
    instead of silently closing the first block.
    """
    problems: list[str] = []
    open_run = 0
    open_info = ""
    open_line = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if not stripped.startswith("```"):
            continue
        run = len(stripped) - len(stripped.lstrip("`"))
        info = stripped[run:].strip()
        if open_run and info:
            problems.append(
                f"line {lineno}: ```{info} opened while the block from line "
                f"{open_line} is still open"
            )
            open_run, open_info, open_line = run, info, lineno
        elif open_run and run >= open_run:
            open_run, open_info, open_line = 0, "", 0
        elif not open_run:
            open_run, open_info, open_line = run, info, lineno
        # A shorter bare fence inside an open block is block content.
    if open_run:
        problems.append(f"line {open_line}: unclosed ```{open_info} block")
    return problems


def _placeholder_residue(text: str) -> list[str]:
    """Return the unique uppercase/digit/underscore placeholders in text."""
    return sorted(set(PLACEHOLDER_RE.findall(text)))


def _real_todo_markers(text: str) -> int:
    """Count real TODO directives outside fences, excluding sweep reminders.

    A directive requires the colon after ``TODO(doc-miner)``. Bare mentions
    and examples inside fenced code blocks do not exempt a file from the
    strict placeholder gate.
    """
    outside_fences = _outside_fenced_code(text)
    without_reminders = PLACEHOLDER_SWEEP_RE.sub("", outside_fences)
    return len(TODO_DIRECTIVE_RE.findall(without_reminders))


def _project_names_for_template(source: str, text: str) -> set[str]:
    """Infer project names that could have produced a scaffolded H1."""
    heading_forms = [source.splitlines()[0]]
    for forms in scaffold_docs._LANG_HEADINGS.values():
        heading_forms.extend(forms)

    names: set[str] = set()
    for heading in heading_forms:
        if "{{PROJECT_NAME}}" not in heading:
            continue
        prefix, suffix = heading.split("{{PROJECT_NAME}}", 1)
        match = re.search(
            rf"^{re.escape(prefix)}(.+?){re.escape(suffix)}$", text, re.MULTILINE
        )
        if match:
            names.add(match.group(1))
    return names


def _deck_project_names(source: str, text: str) -> set[str]:
    """Infer project names that could have produced a deck's headings."""
    forms: set[str] = set()
    for match in scaffold_docs._HTML_HEADING_RE.finditer(source):
        inner = match.group(2)
        if "{{PROJECT_NAME}}" not in inner:
            continue
        forms.add(inner)
        for language in ("en", "zh"):
            rendered = scaffold_docs._rewrite_html_headings(
                f"<h1>{inner}</h1>", language
            )
            forms.add(rendered[len("<h1>") : -len("</h1>")])
    names: set[str] = set()
    for match in scaffold_docs._HTML_HEADING_RE.finditer(text):
        inner = match.group(2)
        for form in forms:
            prefix, suffix = form.split("{{PROJECT_NAME}}", 1)
            if inner.startswith(prefix) and inner.endswith(suffix):
                name = inner[len(prefix) : len(inner) - len(suffix)] if suffix else inner[len(prefix) :]
                if name:
                    names.add(name)
    return names


def _is_pristine_deck(source: str, text: str) -> bool:
    """Return True if ``text`` is a byte-identical render of the deck template."""
    audience_match = re.search(r"<!-- audience: (.+?) -->", text)
    audience_name = audience_match.group(1) if audience_match else None
    for project_name in _deck_project_names(source, text):
        for flavor in ("general", "pinn", "cli", "lib", "monorepo"):
            for language in ("bilingual", "en", "zh"):
                rendered = scaffold_docs._render_deck(
                    source, project_name, audience_name, flavor, language
                )
                if rendered == text:
                    return True
    return False


def _is_pristine_manifest(source: str, text: str) -> bool:
    """Return True if ``text`` is a byte-identical render of the manifest."""
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return False
    width = len(scaffold_docs.MANIFEST_COLUMNS)
    file_index = scaffold_docs.MANIFEST_FILE_INDEX
    files = {row[file_index] for row in rows[1:] if len(row) == width and row[file_index]}
    if scaffold_docs.MANIFEST_FILE not in files:
        return False
    try:
        rendered = scaffold_docs._render_manifest(
            source,
            scaffold_docs.ASSESS_FILE in files,
            scaffold_docs.DECK_FILE in files,
        )
    except csv.Error:
        return False
    return rendered == text


def _is_pristine_scaffold(path: Path, text: str) -> bool:
    """Return True only for byte-identical current-scaffolder output."""
    template = REPO / "assets" / "templates" / path.name
    if not template.is_file():
        return False

    source = template.read_text(encoding="utf-8")
    if path.name == scaffold_docs.DECK_FILE:
        return _is_pristine_deck(source, text)
    if path.name == scaffold_docs.MANIFEST_FILE:
        return _is_pristine_manifest(source, text)
    audience_prefix = ""
    audience_match = re.match(r"<!-- audience: (.+?) -->\n", text)
    if audience_match:
        audience_block = (
            REPO / "assets" / "templates" / "_audience_block.md"
        ).read_text(encoding="utf-8")
        audience_prefix = audience_block.replace(
            "{{AUDIENCE}}", audience_match.group(1)
        )

    for project_name in _project_names_for_template(source, text):
        substituted = source.replace("{{PROJECT_NAME}}", project_name)
        if audience_prefix:
            substituted = (
                audience_prefix.replace("{{PROJECT_NAME}}", project_name)
                + substituted
            )
        languages = ("bilingual", "en", "zh") if path.name in scaffold_docs._LANG_HEADINGS else ("bilingual",)
        for flavor in ("general", "pinn", "cli", "lib", "monorepo"):
            flavored = scaffold_docs._strip_flavors(substituted, flavor)
            for language in languages:
                rendered = scaffold_docs._rewrite_h1(
                    flavored, language, project_name
                )
                if language != "bilingual":
                    rendered = scaffold_docs._rewrite_h2(rendered, language)
                if rendered == text:
                    return True
    return False


def _numeric_placeholder_self_check() -> int:
    """Prove strict mode catches digit-bearing placeholders.

    The fixture deliberately includes the template reminder that used to
    exempt the whole file. It is removed before returning, so the check
    cannot pollute the normal smoke battery.
    """
    expected = ["{{ALIAS_1}}", "{{BACKEND_2}}", "{{CH10_CUSTOM_CB}}"]
    failures = 0
    with tempfile.TemporaryDirectory(prefix="rsm-self-check-") as tmp_dir:
        fixture = Path(tmp_dir) / "numeric_placeholders.md"
        fixture.write_text(
            "> TODO(doc-miner): no remaining `{{...}}` placeholders before publishing.\n\n"
            f"{' '.join(expected)} {{lowercase_not_a_placeholder}}\n",
            encoding="utf-8",
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            strict_failures = _phase5_checks(Path(tmp_dir), strict=True)
            default_failures = _phase5_checks(Path(tmp_dir), strict=False)
        report = output.getvalue()

    detected = all(placeholder in report for placeholder in expected)
    lowercase_ignored = "{{lowercase_not_a_placeholder}}" not in report
    ok = strict_failures == 1 and default_failures == 0 and detected and lowercase_ignored
    _print(
        "self-check: digit-bearing placeholders fail --strict",
        ok,
        "" if ok else (
            f"strict failures={strict_failures}, default failures={default_failures}, "
            f"detected={detected}, lowercase ignored={lowercase_ignored}"
        ),
    )
    return 0 if ok else 1


def _strict_exemption_self_checks() -> int:
    """Prove scaffolded and fenced TODO examples cannot hide placeholders."""
    expected = ["{{ALIAS_1}}", "{{BACKEND_2}}"]
    with tempfile.TemporaryDirectory(prefix="rsm-strict-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        guides = root / "docs" / "guides"
        with contextlib.redirect_stdout(io.StringIO()):
            written, skipped = scaffold_docs.materialize(
                scaffold_docs.locate_templates_dir(),
                guides,
                "Demo",
                force=True,
            )
        topology = guides / "topology.md"
        topology.write_text(
            topology.read_text(encoding="utf-8")
            + f"\n{' '.join(expected)}\n",
            encoding="utf-8",
        )
        scaffold_output = io.StringIO()
        with contextlib.redirect_stdout(scaffold_output):
            scaffold_failures = _phase5_checks(guides, strict=True)
        scaffold_report = scaffold_output.getvalue()

        fenced = root / "fenced_todo.md"
        fenced.write_text(
            "```markdown\n> TODO(doc-miner): example only\n```\n\n"
            f"{' '.join(expected)}\n",
            encoding="utf-8",
        )
        fenced_output = io.StringIO()
        with contextlib.redirect_stdout(fenced_output):
            fenced_failures = _phase5_checks(root, strict=True)
        fenced_report = fenced_output.getvalue()

        directive = root / "directive.md"
        directive.write_text(
            "> TODO(doc-miner): unresolved evidence\n\n"
            f"{' '.join(expected)}\n",
            encoding="utf-8",
        )
        directive_output = io.StringIO()
        with contextlib.redirect_stdout(directive_output):
            directive_failures = _phase5_checks(root, strict=True)
        directive_report = directive_output.getvalue()

    scaffold_ok = (
        topology.name in written
        and not skipped
        and scaffold_failures == 1
        and all(placeholder in scaffold_report for placeholder in expected)
    )
    fenced_ok = (
        fenced_failures == 1
        and all(placeholder in fenced_report for placeholder in expected)
    )
    directive_ok = (
        directive_failures == 1
        and "[WARN] directive.md: skipped 2 placeholder(s)" in directive_report
    )
    _print(
        "self-check: scaffolded topology placeholders fail --strict",
        scaffold_ok,
        "" if scaffold_ok else f"strict failures={scaffold_failures}",
    )
    _print(
        "self-check: fenced TODO example does not exempt --strict",
        fenced_ok,
        "" if fenced_ok else f"strict failures={fenced_failures}",
    )
    _print(
        "self-check: real TODO exemption emits strict warning",
        directive_ok,
        "" if directive_ok else f"strict failures={directive_failures}",
    )
    return 0 if scaffold_ok and fenced_ok and directive_ok else 1


def _version_gate_self_check() -> int:
    """Prove the resource version gate's mismatch and Unreleased behavior."""
    import check_resources

    original_root = check_resources.ROOT
    failures = 0
    scenarios = (
        ("3.0.0", "## [3.0.0]\n", 0),
        ("3.0.0", "## [2.0.0]\n", 1),
        ("1.4.0", "## [Unreleased]\n\n## [1.4.0]\n", 0),
        ("3.0.0", "## [Unreleased]\n\n## [1.4.0]\n", 1),
    )
    try:
        with tempfile.TemporaryDirectory(prefix="rsm-version-self-check-") as tmp_dir:
            root = Path(tmp_dir)
            check_resources.ROOT = root
            for skill_version, changelog, expected in scenarios:
                (root / "SKILL.md").write_text(
                    f"---\nname: demo\nversion: {skill_version}\n---\n",
                    encoding="utf-8",
                )
                (root / "CHANGELOG.md").write_text(
                    changelog, encoding="utf-8"
                )
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    status = check_resources._version_check(strict=True)
                report = output.getvalue()
                ok = status == expected
                if changelog.startswith("## [Unreleased]"):
                    ok = ok and "skipped non-version CHANGELOG heading" in report
                failures += 0 if ok else 1
                _print(
                    f"self-check: version gate {skill_version} vs "
                    f"{changelog.splitlines()[0]}",
                    ok,
                    "" if ok else f"status={status}, expected={expected}",
                )
    finally:
        check_resources.ROOT = original_root
    return failures


def _pristine_combination_self_check() -> int:
    """Prove every language/flavor scaffold is recognized as pristine."""
    failures = 0
    templates = scaffold_docs.locate_templates_dir()
    with tempfile.TemporaryDirectory(prefix="rsm-pristine-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        for lang in ("bilingual", "en", "zh"):
            for flavor in ("general", "pinn", "cli", "lib", "monorepo"):
                out_dir = root / lang / flavor
                with contextlib.redirect_stdout(io.StringIO()):
                    written, skipped = scaffold_docs.materialize(
                        templates,
                        out_dir,
                        "Demo",
                        force=True,
                        write_assess=True,
                        keep_flavor=flavor,
                        lang=lang,
                    )
                mismatches = [
                    name
                    for name in written
                    if not _is_pristine_scaffold(
                        out_dir / name,
                        (out_dir / name).read_text(encoding="utf-8"),
                    )
                ]
                ok = not skipped and len(written) == 6 and not mismatches
                failures += 0 if ok else 1
                _print(
                    f"self-check: pristine scaffold lang={lang} flavor={flavor}",
                    ok,
                    ""
                    if ok
                    else f"written={written}, skipped={skipped}, mismatches={mismatches}",
                )
    return failures


def _language_heading_self_check() -> int:
    """Prove --lang covers all six files and keeps bilingual unchanged."""
    expected = {
        "bilingual": {
            "topology.md": "# Demo — Repository Topology Map",
            "assess.md": "# Demo — Pre-Mining Assessment",
            "README.md": "# Demo 指南中心 / Guide Hub",
            "developer_guide.md": "# Demo 开发者文档 / Developer Guide",
            "user_guide.md": "# Demo 用户文档 / User Guide",
            "tutorial.md": (
                "# Demo 从入门到精通 / From Beginner to Expert Tutorial"
            ),
        },
        "en": {
            "topology.md": "# Demo — Repository Topology Map",
            "assess.md": "# Demo — Pre-Mining Assessment",
            "README.md": "# Demo Guide Hub",
            "developer_guide.md": "# Demo Developer Guide",
            "user_guide.md": "# Demo User Guide",
            "tutorial.md": "# Demo From Beginner to Expert Tutorial",
        },
        "zh": {
            "topology.md": "# Demo — 仓库拓扑图",
            "assess.md": "# Demo — 挖掘前评估",
            "README.md": "# Demo 指南中心",
            "developer_guide.md": "# Demo 开发者文档",
            "user_guide.md": "# Demo 用户文档",
            "tutorial.md": "# Demo 从入门到精通",
        },
    }
    templates = scaffold_docs.locate_templates_dir()
    failures = 0
    with tempfile.TemporaryDirectory(prefix="rsm-lang-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        for lang, headings in expected.items():
            out_dir = root / lang
            with contextlib.redirect_stdout(io.StringIO()):
                written, skipped = scaffold_docs.materialize(
                    templates,
                    out_dir,
                    "Demo",
                    force=True,
                    write_assess=True,
                    lang=lang,
                )
            mismatches = []
            for name, heading in headings.items():
                lines = (out_dir / name).read_text(encoding="utf-8").splitlines()
                if not lines or lines[0] != heading:
                    mismatches.append(name)
            ok = not skipped and len(written) == 6 and not mismatches
            failures += 0 if ok else 1
            _print(
                f"self-check: H1 language coverage lang={lang}",
                ok,
                ""
                if ok
                else f"written={written}, skipped={skipped}, mismatches={mismatches}",
            )
    return failures


def _h2_rewrite_self_check() -> int:
    """Prove the bilingual-H2 convention rewrites and English passes through."""
    cases = [
        ("## 19. Glossary / 术语表", "en", "## 19. Glossary"),
        ("## 19. Glossary / 术语表", "zh", "## 19. 术语表"),
        ("## 3. Choosing a backend / runtime", "zh",
         "## 3. Choosing a backend / runtime"),
        ("## 6. Backend / platform abstraction / 后端与平台抽象", "en",
         "## 6. Backend / platform abstraction"),
        ("## Chapter 2 · Domain / input space basics / 领域与输入空间基础",
         "en", "## Chapter 2 · Domain / input space basics"),
        ("## Chapter 2 · Domain / input space basics / 领域与输入空间基础",
         "zh", "## Chapter 2 · 领域与输入空间基础"),
        ("- Chapter 2 — Repository tour / 仓库导览", "zh",
         "- Chapter 2 — 仓库导览"),
        ("## Persona routing / 你是谁,从哪开始", "zh", "## 你是谁,从哪开始"),
        ("### 18.1 Error triage / 报错急救", "zh", "### 18.1 报错急救"),
    ]
    failures = 0
    for text, lang, expected in cases:
        got = scaffold_docs._rewrite_h2(text, lang)
        ok = got == expected
        failures += 0 if ok else 1
        _print(
            f"self-check: H2 bilingual rewrite lang={lang} {text!r}",
            ok,
            "" if ok else f"expected {expected!r}, got {got!r}",
        )
    return failures


def _flavor_output_self_check() -> int:
    """Prove every flavor is observable and remains a pristine draft."""
    failures = 0
    flavors = ("general", "pinn", "cli", "lib", "monorepo")
    templates = scaffold_docs.locate_templates_dir()
    digests: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="rsm-flavor-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        for flavor in flavors:
            out_dir = root / flavor
            with contextlib.redirect_stdout(io.StringIO()):
                written, skipped = scaffold_docs.materialize(
                    templates,
                    out_dir,
                    "Demo",
                    force=True,
                    keep_flavor=flavor,
                )
            developer_guide = out_dir / "developer_guide.md"
            text = developer_guide.read_text(encoding="utf-8")
            digests[flavor] = hashlib.sha256(text.encode("utf-8")).hexdigest()
            with contextlib.redirect_stdout(io.StringIO()):
                strict_failures = _phase5_checks(out_dir, strict=True)
            pristine = _is_pristine_scaffold(developer_guide, text)
            ok = (
                not skipped
                and len(written) == len(scaffold_docs.TEMPLATE_FILES)
                and strict_failures == 0
                and pristine
            )
            failures += 0 if ok else 1
            _print(
                f"self-check: flavor={flavor} distinct output and strict pristine",
                ok,
                ""
                if ok
                else (
                    f"written={written}, skipped={skipped}, "
                    f"strict failures={strict_failures}, pristine={pristine}"
                ),
            )

    unique = len(set(digests.values())) == len(flavors)
    failures += 0 if unique else 1
    _print(
        "self-check: five flavors produce distinct developer guides",
        unique,
        "" if unique else ", ".join(
            f"{flavor}={digest}" for flavor, digest in digests.items()
        ),
    )
    return failures


def _safe_smoke(*, write: bool, keep_tmp: bool = False, strict: bool = False,
                guides_dir: Path | None = None) -> int:
    """Replicate the AGENTS.md safe smoke test.

    Returns 0 on success. When `write` is False, the scaffolder is
    invoked with `--force` semantics skipped (i.e. not invoked at all),
    which makes this safe to call from `--check-only` mode.

    When `guides_dir` is set, audit that directory in place instead of
    generating a throwaway scaffold. The `strict` flag enables the
    publish-ready check in `_phase5_checks` (only meaningful with a real
    `docs/guides/` set).
    """
    if guides_dir is not None:
        if not guides_dir.is_dir():
            _print(f"guides-dir {guides_dir} is not a directory", False)
            return 1
        return _phase5_checks(guides_dir, strict=strict)

    failures = 0
    tmp_dir = tempfile.mkdtemp(prefix="rsm-smoke-")
    tmp_path = Path(tmp_dir)
    try:
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)

        gen = subprocess.run(
            [sys.executable, str(HERE / "gen_topology.py"), str(tmp_path), "--project-name", "Demo"],
            capture_output=True, text=True,
        )
        if gen.returncode != 0:
            _print("gen_topology.py on throwaway", False, gen.stderr.strip().splitlines()[-1] if gen.stderr else "exit non-zero")
            failures += 1
        else:
            _print("gen_topology.py on throwaway", True, gen.stdout.strip().splitlines()[-1] if gen.stdout else "")

        if write:
            scaff = subprocess.run(
                [sys.executable, str(HERE / "scaffold_docs.py"), str(tmp_path),
                 "--project-name", "Demo", "--force"],
                capture_output=True, text=True,
            )
            if scaff.returncode != 0:
                _print("scaffold_docs.py on throwaway", False, scaff.stderr.strip().splitlines()[-1] if scaff.stderr else "exit non-zero")
                failures += 1
            else:
                _print("scaffold_docs.py on throwaway", True, scaff.stdout.strip().splitlines()[-1] if scaff.stdout else "")
                # Phase-5 checks on the materialized output
                failures += _phase5_checks(tmp_path / "docs" / "guides", strict=strict)
        else:
            _print("scaffold_docs.py skipped (--check-only)", True)
    finally:
        if keep_tmp:
            print(f"[INFO] throwaway dir kept at {tmp_path}")
        else:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    return failures


_EXTERNAL_TAG_RE = re.compile(
    r"<(?:script|link|img|iframe|source|video|audio|embed|object)\b[^>]*"
    r"\b(?:src|href|data)\s*=\s*[\"']\s*(?:https?:)?//",
    re.IGNORECASE,
)
_EXTERNAL_CSS_RE = re.compile(
    r"(?:url\(\s*[\"']?|@import\s+(?:url\(\s*)?[\"']?)\s*(?:https?:)?//",
    re.IGNORECASE,
)


def _deck_external_resource_problems(text: str) -> list[str]:
    problems: list[str] = []
    if _EXTERNAL_TAG_RE.search(text):
        problems.append("external resource attribute")
    if _EXTERNAL_CSS_RE.search(text):
        problems.append("external CSS resource")
    return problems


def _placeholder_gate(name: str, text: str, pristine: bool, strict: bool) -> int:
    """Pristine-aware placeholder/TODO gate shared by md, deck, and manifest."""
    failures = 0
    publish_ready = not pristine and _real_todo_markers(text) == 0
    found = _placeholder_residue(text)
    broken = [p for p in found if p in SCAFFOLDER_PLACEHOLDERS]
    pending = [p for p in found if p not in SCAFFOLDER_PLACEHOLDERS]
    if broken:
        _print(f"{name}: no leftover placeholders", False, f"scaffolder placeholder survived: {broken}")
        failures += 1
    elif strict and pending and publish_ready:
        _print(f"{name}: no leftover placeholders", False, f"found {pending}")
        failures += 1
    else:
        _print(f"{name}: no leftover placeholders", True)
    if pending:
        state = "untouched scaffold" if pristine else "pending fill-in"
        print(f"[INFO] {name}: {len(pending)} Phase-4 placeholder(s) ({state})")
        if strict and not pristine and _real_todo_markers(text):
            print(
                f"[WARN] {name}: skipped {len(pending)} placeholder(s) "
                "because real TODO(doc-miner) directives mark the file as "
                "not publish-ready"
            )
    return failures


def _deck_checks(path: Path, strict: bool) -> int:
    """Phase-5 checks for the self-contained HTML deck."""
    failures = 0
    text = path.read_text(encoding="utf-8")
    pristine = _is_pristine_scaffold(path, text)
    failures += _placeholder_gate(path.name, text, pristine, strict)

    problems = _deck_external_resource_problems(text)
    if problems:
        _print(
            f"{path.name}: self-contained (no external resources)",
            False,
            "; ".join(problems),
        )
        failures += 1
    else:
        _print(f"{path.name}: self-contained (no external resources)", True)

    todo = _real_todo_markers(text)
    if todo:
        print(
            f"[INFO] {path.name}: {todo} real TODO(doc-miner) directive(s) "
            "(expected before Phase 4 fill-in)"
        )
    return failures


def _manifest_checks(path: Path, guides_dir: Path, strict: bool) -> int:
    """Phase-5 checks for the CSV file manifest."""
    failures = 0
    text = path.read_text(encoding="utf-8")
    try:
        rows = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error as exc:
        _print(f"{path.name}: parses as CSV", False, str(exc))
        return 1
    _print(f"{path.name}: parses as CSV", True)

    header = tuple(rows[0]) if rows else ()
    header_ok = header == scaffold_docs.MANIFEST_COLUMNS
    if header_ok:
        _print(f"{path.name}: header matches expected columns", True)
    else:
        _print(
            f"{path.name}: header matches expected columns",
            False,
            f"found {list(header)}",
        )
        failures += 1

    width = len(scaffold_docs.MANIFEST_COLUMNS)
    data = rows[1:]
    bad_width = [i + 2 for i, row in enumerate(data) if len(row) != width]
    if bad_width:
        _print(f"{path.name}: every row has {width} fields", False, f"rows {bad_width}")
        failures += 1
    else:
        _print(f"{path.name}: every row has {width} fields", True)

    file_index = scaffold_docs.MANIFEST_FILE_INDEX
    files = [
        row[file_index].strip()
        for row in data
        if len(row) == width and row[file_index].strip()
    ]
    duplicates = sorted({name for name in files if files.count(name) > 1})
    if duplicates:
        _print(f"{path.name}: file names unique", False, f"duplicate: {duplicates}")
        failures += 1
    else:
        _print(f"{path.name}: file names unique", True)

    expected = {
        name
        for name in (
            *scaffold_docs.TEMPLATE_FILES,
            scaffold_docs.ASSESS_FILE,
            scaffold_docs.DECK_FILE,
            scaffold_docs.MANIFEST_FILE,
        )
        if (guides_dir / name).is_file()
    }
    actual = set(files)
    missing = sorted(expected - actual)
    ghost = sorted(actual - expected)
    if missing or ghost:
        detail = []
        if missing:
            detail.append(f"missing rows: {missing}")
        if ghost:
            detail.append(f"rows for absent files: {ghost}")
        _print(f"{path.name}: rows match generated files", False, "; ".join(detail))
        failures += 1
    else:
        _print(f"{path.name}: rows match generated files", True)

    failures += _placeholder_gate(
        path.name, text, _is_pristine_scaffold(path, text), strict
    )
    todo = _real_todo_markers(text)
    if todo:
        print(
            f"[INFO] {path.name}: {todo} real TODO(doc-miner) directive(s) "
            "(expected before Phase 4 fill-in)"
        )
    return failures


def _phase5_checks(guides_dir: Path, *, strict: bool = False) -> int:
    """Mermaid fences closed, no broken `{{...}}` placeholders in shipped
    files, `TODO(doc-miner)` count printed (informational)."""
    failures = 0

    # 1. Fenced code blocks are balanced and each block is closed.
    for md in sorted(guides_dir.glob("*.md")):
        problems = _fence_problems(md.read_text(encoding="utf-8"))
        if problems:
            _print(f"{md.name}: mermaid fence balanced", False, "; ".join(problems))
            failures += 1
        else:
            _print(f"{md.name}: mermaid fence balanced", True)

    # 2 + 3. Placeholder residue and `<angle-bracket>` slots.
    #   - A surviving `{{PROJECT_NAME}}` / `{{AUDIENCE}}` always fails: the
    #     scaffolder is contracted to substitute those.
    #   - Every other `{{...}}` placeholder and every `<...>` slot is filled
    #     in by hand (Phase 4 / Phase 3), so it is reported as `[INFO]` by
    #     default and only fails under `--strict`, and only for a file that
    #     no longer carries a `TODO(doc-miner)` marker, i.e. claims to be
    #     publish-ready.
    for md in sorted(guides_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        pristine_scaffold = _is_pristine_scaffold(md, text)
        publish_ready = not pristine_scaffold and _real_todo_markers(text) == 0
        failures += _placeholder_gate(md.name, text, pristine_scaffold, strict)

        slots = sorted(set(re.findall(r"<[a-z -]+>", text)))
        if strict and slots and publish_ready:
            _print(f"{md.name}: no <angle-bracket> slots", False, f"found {slots}")
            failures += 1
        else:
            _print(f"{md.name}: no <angle-bracket> slots", True)
        if slots:
            print(f"[INFO] {md.name}: {len(slots)} <angle-bracket> slot(s) pending manual fill-in")

    # 4. Informational: TODO(doc-miner) count per file.
    for md in sorted(guides_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        todo = _real_todo_markers(text)
        if todo:
            print(
                f"[INFO] {md.name}: {todo} real TODO(doc-miner) directive(s) "
                "(expected before Phase 4 fill-in)"
            )

    deck = guides_dir / scaffold_docs.DECK_FILE
    if deck.is_file():
        failures += _deck_checks(deck, strict)

    manifest = guides_dir / scaffold_docs.MANIFEST_FILE
    if manifest.is_file():
        failures += _manifest_checks(manifest, guides_dir, strict)

    return failures


def _deck_self_checks() -> int:
    """Prove deck scaffold language, audience, pristine, and gate behavior."""
    failures = 0
    templates = scaffold_docs.locate_templates_dir()
    expected_titles = {
        "bilingual": "<title>Demo — Project Overview / 项目速览</title>",
        "en": "<title>Demo — Project Overview</title>",
        "zh": "<title>Demo — 项目速览</title>",
    }
    expected_h2 = {
        "bilingual": "What this repository does / 仓库定位",
        "en": "What this repository does",
        "zh": "仓库定位",
    }
    with tempfile.TemporaryDirectory(prefix="rsm-deck-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        for lang in ("bilingual", "en", "zh"):
            for audience in (None, "contributor"):
                out_dir = root / f"{lang}-{audience or 'none'}"
                with contextlib.redirect_stdout(io.StringIO()):
                    written, skipped = scaffold_docs.materialize(
                        templates,
                        out_dir,
                        "Demo",
                        force=True,
                        write_deck=True,
                        audience_name=audience,
                        lang=lang,
                    )
                deck = out_dir / "deck.html"
                text = deck.read_text(encoding="utf-8") if deck.is_file() else ""
                ok = (
                    "deck.html" in written
                    and not skipped
                    and deck.is_file()
                    and expected_titles[lang] in text
                    and expected_h2[lang] in text
                    and ("<!-- audience: contributor -->" in text) == (audience == "contributor")
                    and ("Audience · contributor" in text) == (audience == "contributor")
                    and "{{PROJECT_NAME}}" not in text
                    and "{{AUDIENCE_BADGE}}" not in text
                    and _is_pristine_scaffold(deck, text)
                )
                failures += 0 if ok else 1
                _print(
                    f"self-check: deck scaffold lang={lang} audience={audience or 'none'}",
                    ok,
                    "" if ok else f"written={written}, skipped={skipped}",
                )
                if ok:
                    with contextlib.redirect_stdout(io.StringIO()):
                        strict_failures = _phase5_checks(out_dir, strict=True)
                    strict_ok = strict_failures == 0
                    failures += 0 if strict_ok else 1
                    _print(
                        f"self-check: pristine deck passes strict lang={lang} audience={audience or 'none'}",
                        strict_ok,
                        "" if strict_ok else f"strict failures={strict_failures}",
                    )

        bad_dir = root / "external"
        with contextlib.redirect_stdout(io.StringIO()):
            scaffold_docs.materialize(templates, bad_dir, "Demo", force=True, write_deck=True)
        deck = bad_dir / "deck.html"
        deck.write_text(
            deck.read_text(encoding="utf-8").replace(
                "</body>",
                '<script src="https://cdn.example.com/app.js"></script>\n</body>',
            ),
            encoding="utf-8",
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ext_failures = _phase5_checks(bad_dir, strict=False)
        ok = (
            ext_failures >= 1
            and "self-contained" in out.getvalue()
            and "FAIL" in out.getvalue()
        )
        failures += 0 if ok else 1
        _print("self-check: deck external resource fails", ok, "" if ok else f"failures={ext_failures}")

        mod_dir = root / "modified"
        with contextlib.redirect_stdout(io.StringIO()):
            scaffold_docs.materialize(templates, mod_dir, "Demo", force=True, write_deck=True)
        deck = mod_dir / "deck.html"
        deck.write_text(
            deck.read_text(encoding="utf-8") + "\n{{UNRESOLVED_FACT}}\n",
            encoding="utf-8",
        )
        mod_out = io.StringIO()
        with contextlib.redirect_stdout(mod_out):
            mod_failures = _phase5_checks(mod_dir, strict=True)
        ok = mod_failures == 1 and "{{UNRESOLVED_FACT}}" in mod_out.getvalue()
        failures += 0 if ok else 1
        _print("self-check: edited deck placeholder fails --strict", ok, "" if ok else f"failures={mod_failures}")
    return failures


def _manifest_self_checks() -> int:
    """Prove manifest row filtering, pristine detection, and failure cases."""
    failures = 0
    templates = scaffold_docs.locate_templates_dir()
    width = len(scaffold_docs.MANIFEST_COLUMNS)
    with tempfile.TemporaryDirectory(prefix="rsm-manifest-self-check-") as tmp_dir:
        root = Path(tmp_dir)
        for assess, deck in ((False, False), (True, False), (False, True), (True, True)):
            out_dir = root / f"assess-{int(assess)}-deck-{int(deck)}"
            with contextlib.redirect_stdout(io.StringIO()):
                written, skipped = scaffold_docs.materialize(
                    templates,
                    out_dir,
                    "Demo",
                    force=True,
                    write_assess=assess,
                    write_deck=deck,
                    write_manifest=True,
                )
            manifest = out_dir / "manifest.csv"
            text = manifest.read_text(encoding="utf-8") if manifest.is_file() else ""
            rows = list(csv.reader(io.StringIO(text))) if text else []
            file_index = scaffold_docs.MANIFEST_FILE_INDEX
            files = {row[file_index] for row in rows[1:] if len(row) == width}
            expected = set(scaffold_docs.TEMPLATE_FILES) | {scaffold_docs.MANIFEST_FILE}
            if assess:
                expected.add(scaffold_docs.ASSESS_FILE)
            if deck:
                expected.add(scaffold_docs.DECK_FILE)
            expected_count = (
                len(scaffold_docs.TEMPLATE_FILES)
                + 1
                + int(assess)
                + int(deck)
            )
            ok = (
                "manifest.csv" in written
                and not skipped
                and len(written) == expected_count
                and rows
                and tuple(rows[0]) == scaffold_docs.MANIFEST_COLUMNS
                and all(len(row) == width for row in rows[1:])
                and files == expected
                and _is_pristine_scaffold(manifest, text)
                and "{{PROJECT_NAME}}" not in text
            )
            failures += 0 if ok else 1
            _print(
                f"self-check: manifest scaffold assess={assess} deck={deck}",
                ok,
                ""
                if ok
                else f"written={written}, skipped={skipped}, files={sorted(files)}",
            )

        lang_dir = root / "invariant"
        base_dir = root / "invariant-base"
        with contextlib.redirect_stdout(io.StringIO()):
            scaffold_docs.materialize(
                templates,
                lang_dir,
                "Demo",
                force=True,
                write_manifest=True,
                lang="zh",
                audience_name="contributor",
            )
            scaffold_docs.materialize(
                templates,
                base_dir,
                "Demo",
                force=True,
                write_manifest=True,
            )
        ok = (
            (lang_dir / "manifest.csv").read_text(encoding="utf-8")
            == (base_dir / "manifest.csv").read_text(encoding="utf-8")
        )
        failures += 0 if ok else 1
        _print("self-check: manifest unaffected by --lang/--audience", ok)

        def run_case(name: str, content: str, *, strict: bool = False) -> tuple[int, str]:
            case_dir = root / name
            case_dir.mkdir()
            for md in base_dir.glob("*.md"):
                shutil.copy2(md, case_dir / md.name)
            (case_dir / "manifest.csv").write_text(content, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                count = _phase5_checks(case_dir, strict=strict)
            return count, out.getvalue()

        good = (base_dir / "manifest.csv").read_text(encoding="utf-8")
        count, report = run_case("pristine-strict", good, strict=True)
        ok = count == 0
        failures += 0 if ok else 1
        _print("self-check: pristine manifest passes --strict", ok, "" if ok else f"failures={count}")

        count, report = run_case("malformed", 'file,role\n"unterminated\n', strict=False)
        ok = count >= 1 and "parses as CSV" in report and "FAIL" in report
        failures += 0 if ok else 1
        _print("self-check: malformed manifest fails", ok, "" if ok else f"failures={count}")

        missing = "\n".join(
            line for line in good.splitlines() if not line.startswith("README.md,")
        ) + "\n"
        count, report = run_case("missing-row", missing, strict=False)
        ok = (
            count >= 1
            and "rows match generated files" in report
            and "README.md" in report
            and "FAIL" in report
        )
        failures += 0 if ok else 1
        _print("self-check: manifest missing row fails", ok, "" if ok else f"failures={count}")

        ghost = good + "ghost.md,Ghost,Everyone,x,y,z\n"
        count, report = run_case("ghost-row", ghost, strict=False)
        ok = count >= 1 and "ghost.md" in report and "rows match generated files" in report
        failures += 0 if ok else 1
        _print("self-check: manifest ghost row fails", ok, "" if ok else f"failures={count}")

        duplicate = good + "README.md,Duplicate,Everyone,x,y,z\n"
        count, report = run_case("duplicate", duplicate, strict=False)
        ok = count >= 1 and "file names unique" in report and "README.md" in report
        failures += 0 if ok else 1
        _print("self-check: manifest duplicate file fails", ok, "" if ok else f"failures={count}")

        edited = good.replace("{{README_CORE_CONTENT}}", "Core overview")
        count, report = run_case("edited-strict", edited, strict=True)
        ok = count >= 1 and "{{" in report and "FAIL" in report
        failures += 0 if ok else 1
        _print("self-check: edited manifest placeholder fails --strict", ok, "" if ok else f"failures={count}")
    return failures


def _cli_extras_self_checks() -> int:
    """Prove the --deck/--manifest CLI contract end to end.

    Covers file existence for each flag and both flags together, strict
    audit seeing the extras, skip-if-exists, --force overwrite, and
    missing-template exit 1 for each flag.
    """
    failures = 0
    script = HERE / "scaffold_docs.py"
    templates_root = REPO / "assets" / "templates"

    def scaffold(repo: Path, *extra: str):
        return subprocess.run(
            [
                sys.executable,
                str(script),
                str(repo),
                "--project-name",
                "Demo",
                *extra,
            ],
            capture_output=True,
            text=True,
        )

    with tempfile.TemporaryDirectory(prefix="rsm-cli-extras-") as tmp_dir:
        root = Path(tmp_dir)

        for flag, filename, other in (
            ("--deck", scaffold_docs.DECK_FILE, scaffold_docs.MANIFEST_FILE),
            ("--manifest", scaffold_docs.MANIFEST_FILE, scaffold_docs.DECK_FILE),
        ):
            single = root / f"single-{filename}"
            single.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=single, check=True)
            proc = scaffold(single, flag)
            guides = single / "docs" / "guides"
            ok = (
                proc.returncode == 0
                and (guides / filename).is_file()
                and not (guides / other).exists()
            )
            failures += 0 if ok else 1
            _print(
                f"self-check: CLI {flag} creates only {filename}",
                ok,
                ""
                if ok
                else f"rc={proc.returncode}, stdout={proc.stdout.strip()!r}, stderr={proc.stderr.strip()!r}",
            )

        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        proc = scaffold(repo, "--deck", "--manifest")
        guides = repo / "docs" / "guides"
        ok = (
            proc.returncode == 0
            and (guides / scaffold_docs.DECK_FILE).is_file()
            and (guides / scaffold_docs.MANIFEST_FILE).is_file()
            and len(list(guides.iterdir())) == 7
        )
        failures += 0 if ok else 1
        _print(
            "self-check: CLI --deck --manifest creates 7 files",
            ok,
            ""
            if ok
            else f"rc={proc.returncode}, stdout={proc.stdout.strip()!r}, stderr={proc.stderr.strip()!r}",
        )

        audit_out = io.StringIO()
        with contextlib.redirect_stdout(audit_out):
            audit_failures = _phase5_checks(guides, strict=True)
        audit_text = audit_out.getvalue()
        ok = (
            audit_failures == 0
            and "deck.html: self-contained (no external resources)" in audit_text
            and "manifest.csv: rows match generated files" in audit_text
        )
        failures += 0 if ok else 1
        _print(
            "self-check: CLI --deck --manifest output is audited by --strict",
            ok,
            "" if ok else f"failures={audit_failures}",
        )

        deck = guides / scaffold_docs.DECK_FILE
        manifest = guides / scaffold_docs.MANIFEST_FILE
        deck_before = deck.read_bytes()
        manifest_before = manifest.read_bytes()
        proc = scaffold(repo, "--deck", "--manifest")
        ok = (
            proc.returncode == 0
            and f"skipped (exists): {deck.resolve()}" in proc.stdout
            and f"skipped (exists): {manifest.resolve()}" in proc.stdout
            and deck.read_bytes() == deck_before
            and manifest.read_bytes() == manifest_before
        )
        failures += 0 if ok else 1
        _print(
            "self-check: CLI --deck --manifest skips existing extras",
            ok,
            "" if ok else f"rc={proc.returncode}, stdout={proc.stdout.strip()!r}",
        )

        deck.write_text("STALE", encoding="utf-8")
        manifest.write_text("STALE", encoding="utf-8")
        proc = scaffold(repo, "--deck", "--manifest", "--force")
        ok = (
            proc.returncode == 0
            and deck.read_bytes() == deck_before
            and manifest.read_bytes() == manifest_before
        )
        failures += 0 if ok else 1
        _print(
            "self-check: CLI --deck --manifest --force overwrites extras",
            ok,
            "" if ok else f"rc={proc.returncode}, stderr={proc.stderr.strip()!r}",
        )

        for flag, filename in (
            ("--deck", scaffold_docs.DECK_FILE),
            ("--manifest", scaffold_docs.MANIFEST_FILE),
        ):
            fake_root = root / f"missing-{filename}"
            (fake_root / "scripts").mkdir(parents=True)
            shutil.copy2(script, fake_root / "scripts" / "scaffold_docs.py")
            templates = fake_root / "assets" / "templates"
            templates.mkdir(parents=True)
            for template in templates_root.iterdir():
                if template.is_file() and template.name != filename:
                    shutil.copy2(template, templates / template.name)
            target = fake_root / "target"
            target.mkdir()
            proc = subprocess.run(
                [
                    sys.executable,
                    str(fake_root / "scripts" / "scaffold_docs.py"),
                    str(target),
                    "--project-name",
                    "Demo",
                    flag,
                ],
                capture_output=True,
                text=True,
            )
            ok = (
                proc.returncode == 1
                and "is missing" in proc.stderr
                and filename in proc.stderr
            )
            failures += 0 if ok else 1
            _print(
                f"self-check: CLI {flag} missing template exits 1",
                ok,
                "" if ok else f"rc={proc.returncode}, stderr={proc.stderr.strip()!r}",
            )
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check-only", action="store_true",
                        help="Run only the topology generation step (it still writes into the "
                             "throwaway dir); skip the Phase-4 scaffolder step.")
    parser.add_argument("--strict", action="store_true",
                        help="Full Phase-5 publish gate: also fail on Phase-4 placeholders and "
                             "<angle-bracket> slots left in a publish-ready file. The template "
                             "placeholder-sweep reminder does not make a file publish-ready; "
                             "byte-identical untouched scaffold output remains exempt.")
    parser.add_argument("--keep-tmp", action="store_true",
                        help="Leave the throwaway directory behind for inspection (its path is printed).")
    parser.add_argument("--guides-dir", type=Path, default=None,
                        help="Audit an existing docs/guides/ directory in place "
                             "(no throwaway generation). Combined with --strict, "
                             "fail on Phase-4 placeholders and <...> slots in "
                             "publish-ready files (no TODO(doc-miner) marker).")
    args = parser.parse_args(argv)

    if not (HERE / "gen_topology.py").is_file():
        print(f"error: {HERE / 'gen_topology.py'} not found", file=sys.stderr)
        return 2
    if not (HERE / "scaffold_docs.py").is_file():
        print(f"error: {HERE / 'scaffold_docs.py'} not found", file=sys.stderr)
        return 2

    print(f"repo-doc-miner smoke test (check_only={args.check_only}, strict={args.strict})")
    print(f"  repo: {REPO}")
    print()

    failures = _numeric_placeholder_self_check()
    failures += _strict_exemption_self_checks()
    failures += _version_gate_self_check()
    failures += _pristine_combination_self_check()
    failures += _flavor_output_self_check()
    failures += _language_heading_self_check()
    failures += _h2_rewrite_self_check()
    failures += _deck_self_checks()
    failures += _manifest_self_checks()
    failures += _cli_extras_self_checks()
    failures += _safe_smoke(write=not args.check_only, keep_tmp=args.keep_tmp,
                            strict=args.strict, guides_dir=args.guides_dir)
    print()
    if failures:
        print(f"FAILED: {failures} check(s) did not pass.", file=sys.stderr)
        return 1
    print("OK: all checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
