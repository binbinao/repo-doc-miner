#!/usr/bin/env bash
# tools/release_main.sh — sync the user-facing skill surface from `dev` to `main`.
#
# Usage:
#   tools/release_main.sh [--push]
#
# Branch model:
#   dev   Full repository: scripts, templates, references, plus development-only
#         files (AGENTS.md, CLAUDE.md, Makefile, CI, docs/, .superpowers/, tools/).
#   main  Release package: only the files an installed skill needs.
#
# Allowlist shipped to main:
#   SKILL.md, LICENSE, README.md, CHANGELOG.md,
#   assets/templates/, references/, scripts/,
#   .github/workflows/ci.yml (main's branch protection requires the `ci`
#   checks on PRs, so the release workflow stays on main)
#
# Builds the new `main` tree from the committed `dev` ref through a temporary
# index, so the checked-out branch and working tree are never touched. If the
# shipped files on `dev` already match `main`'s tree it exits 0 without
# creating a commit.
#
# --push  Push `dev`, then the updated `main`, to origin (fast-forward only;
#         never forced). Release tags belong on the resulting `main` commit.
#
# Exit codes:
#   0  main updated, or already up to date
#   1  missing local branch/ref or git failure
#   2  usage error or --push failed

set -euo pipefail

usage() {
  cat <<'EOF'
Usage: tools/release_main.sh [--push]

Rebuild the `main` release branch from the committed `dev` branch, keeping
only the shipped skill surface: SKILL.md, LICENSE, README.md, CHANGELOG.md,
assets/templates/, references/, scripts/, and .github/workflows/ci.yml.

  --push   also push dev and main to origin (fast-forward only)
  -h, --help
EOF
}

PUSH=0
case "${1:-}" in
  "") ;;
  --push) PUSH=1 ;;
  -h|--help) usage; exit 0 ;;
  *) echo "release_main.sh: unknown argument: $1" >&2; usage >&2; exit 2 ;;
esac

cd "$(git rev-parse --show-toplevel)"

DEV_REF="dev"
MAIN_REF="main"
REMOTE="origin"

for ref in "$DEV_REF" "$MAIN_REF"; do
  if ! git rev-parse -q --verify "refs/heads/$ref" >/dev/null; then
    echo "release_main.sh: local branch '$ref' not found" >&2
    exit 1
  fi
done

tmp_index=$(mktemp -u "${TMPDIR:-/tmp}/rdm-release-index.XXXXXX")
cleanup() { rm -f "$tmp_index"; }
trap cleanup EXIT

GIT_INDEX_FILE="$tmp_index" git read-tree "$DEV_REF"
while IFS= read -r -d '' path; do
  case "$path" in
    SKILL.md|LICENSE|README.md|CHANGELOG.md|.github/workflows/ci.yml) ;;
    assets/templates/*|references/*|scripts/*) ;;
    *) GIT_INDEX_FILE="$tmp_index" git update-index --force-remove -- "$path" ;;
  esac
done < <(GIT_INDEX_FILE="$tmp_index" git ls-files -z)

new_tree=$(GIT_INDEX_FILE="$tmp_index" git write-tree)
old_main=$(git rev-parse "$MAIN_REF")
old_tree=$(git rev-parse "$MAIN_REF^{tree}")

if [[ "$new_tree" == "$old_tree" ]]; then
  echo "main is already up to date with dev's shipped files (tree ${new_tree:0:12})."
  if [[ "$PUSH" == 1 ]]; then
    git push "$REMOTE" "$DEV_REF":refs/heads/"$DEV_REF"
    echo "pushed $DEV_REF to $REMOTE; $MAIN_REF unchanged"
  fi
  exit 0
fi

version=$(git show "$DEV_REF:SKILL.md" | sed -n 's/^version:[[:space:]]*\([^[:space:]#]*\).*/\1/p' | head -n 1)
dev_sha=$(git rev-parse --short "$DEV_REF")
if [[ -n "$version" ]]; then
  subject="chore(release): sync main for v${version} from dev@${dev_sha}"
else
  subject="chore(release): sync main from dev@${dev_sha}"
fi

new_commit=$(git commit-tree "$new_tree" -p "$old_main" -m "$subject")
git update-ref -m "$subject" "refs/heads/$MAIN_REF" "$new_commit" "$old_main"

echo "updated $MAIN_REF: $old_main -> $new_commit"
echo "  $subject"
echo "  shipped files: $(git ls-tree -r --name-only "$new_commit" | wc -l | tr -d ' ')"
git diff --stat "$old_main" "$new_commit" | tail -n 1 || true

if [[ "$PUSH" == 1 ]]; then
  git push "$REMOTE" "$DEV_REF":refs/heads/"$DEV_REF"
  git push "$REMOTE" "$MAIN_REF":refs/heads/"$MAIN_REF"
  echo "pushed $DEV_REF and $MAIN_REF to $REMOTE"
fi
