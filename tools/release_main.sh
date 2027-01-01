#!/usr/bin/env bash
# tools/release_main.sh — sync the user-facing skill surface from `dev` to `main`.
#
# Usage:
#   tools/release_main.sh [--push]
#
# Branch model:
#   dev   Full repository: scripts, templates, references, plus development-only
#         files (AGENTS.md, CLAUDE.md, Makefile, docs/, .superpowers/, tools/).
#   main  Release package: only the files an installed skill needs, plus
#         .github/workflows/ci.yml (main's branch protection requires the
#         `ci` checks on PRs, so the release workflow stays on main).
#
# Allowlist shipped to main:
#   SKILL.md, LICENSE, README.md, CHANGELOG.md,
#   assets/templates/, references/, scripts/,
#   .github/workflows/ci.yml
#
# Builds the new `main` tree from the committed `dev` ref through a temporary
# index, so the checked-out branch and working tree are never touched. If the
# shipped files on `dev` already match `main`'s tree it exits 0 without
# creating a commit.
#
# `main` is protected (PR + required `ci` checks), so this script never pushes
# to `main` directly. With --push it pushes `dev`, pushes the new `main` commit
# to a release branch `release/main-<dev-sha>`, and (when `gh` is available)
# opens a PR into `main`. Merge the PR after the required checks pass.
#
# Exit codes:
#   0  main updated locally / already up to date (and pushes succeeded with --push)
#   1  missing local branch/ref or git failure
#   2  usage error or push/PR creation failure

set -euo pipefail

usage() {
  cat <<'EOF'
Usage: tools/release_main.sh [--push]

Rebuild the `main` release branch from the committed `dev` branch, keeping
only the shipped skill surface: SKILL.md, LICENSE, README.md, CHANGELOG.md,
assets/templates/, references/, scripts/, and .github/workflows/ci.yml.

Without --push the script only updates the local `main` ref (working tree
untouched). With --push it pushes dev, pushes the new main commit to a
release branch `release/main-<dev-sha>`, and opens a PR into main with gh
when available. `main` is protected: merge the PR after checks pass.

  --push   push dev + release branch, open the release PR when `gh` exists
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

fail() { echo "release_main.sh: $*" >&2; exit 2; }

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
    git push "$REMOTE" "refs/heads/$DEV_REF:refs/heads/$DEV_REF" || fail "could not push $DEV_REF to $REMOTE"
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
  git push "$REMOTE" "refs/heads/$DEV_REF:refs/heads/$DEV_REF" || fail "could not push $DEV_REF to $REMOTE"

  release_branch="release/main-${dev_sha}"
  git push "$REMOTE" "refs/heads/$MAIN_REF:refs/heads/$release_branch" \
    || fail "could not push $release_branch to $REMOTE (does the branch already exist at a different commit?)"
  echo "pushed $DEV_REF and $release_branch to $REMOTE"

  if command -v gh >/dev/null 2>&1; then
    pr_url=$(gh pr view "$release_branch" --json url --jq .url 2>/dev/null || true)
    if [[ -z "$pr_url" ]]; then
      pr_url=$(gh pr create --base "$MAIN_REF" --head "$release_branch" --title "$subject" \
        --body "Syncs main to the shipped skill surface from dev@${dev_sha}. Generated by tools/release_main.sh." 2>&1) \
        || fail "gh pr create failed: $pr_url"
    fi
    echo "release PR: $pr_url"
    echo "merge after the required checks pass: gh pr merge --merge --delete-branch"
  else
    echo "gh not found; open a PR from $release_branch into $MAIN_REF manually."
  fi
else
  echo "next: rerun with --push to push dev + release branch and open a PR into $MAIN_REF"
fi
