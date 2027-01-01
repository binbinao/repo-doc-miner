#!/usr/bin/env python3
"""Cross-check the SKILL.md `## Resources` section against the actual
files under `assets/templates/`, `references/`, and `scripts/`.

Run via `python3 scripts/check_resources.py`. By default the checks are
informational and always exit 0. Use this to spot drift after adding a new
template or reference: if the script reports "1 disk file missing from
SKILL.md", add the new file to the `## Resources` section.

Pass `--strict` to make the version check a gate: the newest semantic
version heading in CHANGELOG.md must equal the `version` field in
SKILL.md frontmatter. Non-version headings such as `[Unreleased]` are
skipped and reported. Resource drift remains informational in both modes.

Exit codes
----------
    0  checks completed; without --strict this is always the result
    1  --strict was passed and the versions differ or cannot be parsed
    2  invocation error (unknown argument)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# Files to exclude from the disk-side scan (not user-facing assets).
EXCLUDE = {
    "__pycache__",
}
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def _skill_version() -> str | None:
    """Read the version field from SKILL.md's YAML-style frontmatter."""
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(r"^version:\s*[\"']?([^\"'\s#]+)", line)
        if match:
            return match.group(1)
    return None


def _latest_changelog_version() -> tuple[str | None, list[str]]:
    """Return the newest version heading and any skipped non-version headings."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    skipped: list[str] = []
    for match in re.finditer(r"^##\s+\[([^\]]+)\]", text, re.MULTILINE):
        candidate = match.group(1).strip()
        if VERSION_RE.fullmatch(candidate):
            return candidate, skipped
        skipped.append(candidate)
    return None, skipped


def _disk_files() -> dict[str, list[str]]:
    """Return {category: [path-glob, ...]} for the 3 resource categories."""
    out: dict[str, list[str]] = {"templates": [], "references": [], "scripts": []}
    templates_root = ROOT / "assets" / "templates"
    if templates_root.is_dir():
        for path in sorted(templates_root.iterdir()):
            if path.is_file() and path.suffix in (".md", ".html", ".csv"):
                out["templates"].append(f"assets/templates/{path.name}")
    for md in sorted((ROOT / "references").glob("*.md")):
        out["references"].append(f"references/{md.name}")
    for sh in sorted((ROOT / "scripts").glob("*.py")):
        if sh.name in EXCLUDE:
            continue
        out["scripts"].append(f"scripts/{sh.name}")
    for sh in sorted((ROOT / "scripts").glob("*.sh")):
        out["scripts"].append(f"scripts/{sh.name}")
    return out


def _skill_entries() -> dict[str, list[str]]:
    """Return {category: [path-glob, ...]} parsed from SKILL.md `## Resources`."""
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    # `## Resources` is a top-level H2 in SKILL.md; its `###` subsections
    # are `### scripts/`, `### assets/templates/`, `### references/`.
    out: dict[str, list[str]] = {"templates": [], "references": [], "scripts": []}
    in_resources = False
    current_cat: str | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            in_resources = line.startswith("## Resources")
            current_cat = None
            continue
        if not in_resources:
            continue
        if line.startswith("### "):
            sub = line[len("### "):].strip().rstrip("/")
            if sub in ("scripts", "assets/templates", "references"):
                current_cat = {
                    "scripts": "scripts",
                    "assets/templates": "templates",
                    "references": "references",
                }[sub]
            else:
                current_cat = None
            continue
        if current_cat is None or not line.startswith("- "):
            continue
        # Each bullet is `- \`path/to/file\` — desc`. Capture the first
        # backtick-quoted token (the file path).
        match = re.search(r"`([^`]+)`", line)
        if match:
            path = match.group(1)
            # SKILL.md writes paths as `assets/templates/...` (no
            # leading `./`); normalise.
            out[current_cat].append(path)
    return out


def _version_check(strict: bool) -> int:
    skill_version = _skill_version()
    changelog_version, skipped = _latest_changelog_version()
    for heading in skipped:
        print(f"  INFO skipped non-version CHANGELOG heading: [{heading}]")

    if skill_version is None or changelog_version is None:
        detail = (
            f"SKILL.md version={skill_version!r}, "
            f"latest CHANGELOG version={changelog_version!r}"
        )
        marker = "FAIL" if strict else "INFO"
        print(f"  {marker} version check could not parse both versions: {detail}")
        return 1 if strict else 0

    if skill_version == changelog_version:
        print(
            f"  OK   version match: SKILL.md {skill_version} == "
            f"CHANGELOG.md {changelog_version}"
        )
        return 0

    marker = "FAIL" if strict else "INFO"
    print(
        f"  {marker} version mismatch: SKILL.md {skill_version} != "
        f"CHANGELOG.md {changelog_version}"
    )
    return 1 if strict else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when the newest CHANGELOG.md version differs from SKILL.md.",
    )
    args = parser.parse_args(argv)

    disk = _disk_files()
    skill = _skill_entries()
    print("check_resources.py — SKILL.md Resources vs disk")
    print()
    for cat in ("templates", "references", "scripts"):
        d = set(disk[cat])
        s = set(skill[cat])
        only_disk = d - s
        only_skill = s - d
        print(f"### {cat}")
        print(f"  disk: {len(d):3d}   SKILL.md: {len(s):3d}   in both: {len(d & s):3d}")
        if only_disk:
            for p in sorted(only_disk):
                print(f"  INFO disk-only: {p}")
        if only_skill:
            for p in sorted(only_skill):
                print(f"  INFO skill-only (may be a mention in prose, not a link): {p}")
        print()
    print("### version")
    status = _version_check(args.strict)
    print()
    if status:
        print("FAILED: strict version check did not pass.", file=sys.stderr)
        return status
    mode = "strict version gate enabled" if args.strict else "informational; does not fail the build"
    print(f"OK: check complete ({mode}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
