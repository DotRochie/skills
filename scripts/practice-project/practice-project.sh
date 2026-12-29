#!/usr/bin/env bash
set -euo pipefail

# Creates and resets the practice project: a tiny throwaway repo for trying
# this checkout's skills in real agent runs. See README.md in this folder.

# An exported CDPATH would send a relative `cd` to some other directory.
unset CDPATH

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
SKILLS="$HERE/../../skills"
FEATURE=".scratch/pantry-commands"
# Written inside `.git`, so a run never sees it and a clone never carries it.
# It holds the kind of spec and the project's path, and marks a directory
# `reset` may delete. The path keeps `reset` from deleting a copy.
MARKER=".git/practice-project"

fail() {
  echo "error: $1" >&2
  exit 1
}

usage() {
  cat >&2 <<EOF
usage: $(basename "$0") create [--buildable] [DIR]
       $(basename "$0") reset [DIR]

DIR defaults to ${TMPDIR:-/tmp}/practice-project.
--buildable leaves out the tickets that can't be built as written.
EOF
  exit 2
}

# Succeeds if a directory, which may not exist yet, is inside a git repo.
in_a_repo() {
  local dir="$1"
  while [ ! -d "$dir" ]; do dir="$(dirname "$dir")"; done
  git -C "$dir" rev-parse --git-dir >/dev/null 2>&1
}

# The same set as link-skills.sh: everything but `deprecated/` and `misc/`.
copy_skills() {
  local skill_md
  mkdir -p "$1"
  while IFS= read -r -d '' skill_md; do
    cp -R "$(dirname "$skill_md")" "$1/"
  done < <(find "$SKILLS" -name SKILL.md -not -path '*/node_modules/*' -not -path '*/deprecated/*' -not -path '*/misc/*' -print0)
}

# What `/setup-matt-pocock-skills` writes for a local markdown tracker.
configure_skills() {
  local seeds="$SKILLS/engineering/setup-matt-pocock-skills"
  mkdir -p docs/agents
  cp "$seeds/issue-tracker-local.md" docs/agents/issue-tracker.md
  cp "$seeds/triage-labels.md" "$seeds/domain.md" docs/agents/
  cat >CLAUDE.md <<'EOF'
# Pantry

Run the tests with `python3 -m unittest`. There is no typechecker.

## Agent skills

### Issue tracker

Local markdown files under `.scratch/`, committed with the code. See `docs/agents/issue-tracker.md`.

### Triage labels

The default names. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. See `docs/agents/domain.md`.
EOF
}

create() {
  local kind="$1" project="$2"
  if [ -e "$project" ] && [ -n "$(ls -A "$project")" ]; then
    fail "$project is not empty. To start it again, use reset."
  fi
  if in_a_repo "$project"; then fail "$project is inside another git repo."; fi

  mkdir -p "$project"
  cp -R "$HERE/template/." "$project"
  copy_skills "$project/.claude/skills"
  if [ "$kind" = full ]; then
    cp "$HERE"/contradiction/[0-9]*.md "$project/$FEATURE/issues/"
    cat "$HERE/contradiction/spec-section.md" >>"$project/$FEATURE/spec.md"
  fi

  cd "$project"
  configure_skills
  git init --quiet --initial-branch=main
  printf '%s\n' "$kind" "$(pwd -P)" >"$MARKER"
  git config user.name "Practice Project"
  git config user.email "practice@example.invalid"
  git config commit.gpgsign false
  # Your global gitignore may list `.claude/` or `.scratch/`.
  git config core.excludesFile /dev/null
  git add --all
  git commit --quiet --message "Start the pantry project"
  echo "created $(pwd) ($kind spec)"
}

reset() {
  local project="$1" kind path
  local refusal="$project was not created by this script, so it will not be deleted."
  [ -f "$project/$MARKER" ] || fail "$refusal"
  project="$(cd "$project" && pwd -P)"
  { read -r kind && IFS= read -r path; } <"$project/$MARKER" || fail "$refusal"
  [ "$path" = "$project" ] || fail "$refusal"
  case "$kind" in full | buildable) ;; *) fail "$refusal" ;; esac
  if in_a_repo "$(dirname "$project")"; then fail "$project is now inside another git repo, so it could not be created again."; fi
  cd /
  rm -rf "$project"
  create "$kind" "$project"
}

command="${1:-}"
[ $# -gt 0 ] && shift
kind=full
if [ "$command" = create ] && [ "${1:-}" = --buildable ]; then
  kind=buildable
  shift
fi
[ $# -le 1 ] || usage
project="${1-${TMPDIR:-/tmp}/practice-project}"
case "$project" in
  -* | "") usage ;;
  /*) ;;
  *) project="$PWD/$project" ;;
esac

case "$command" in
  create) create "$kind" "$project" ;;
  reset) reset "$project" ;;
  *) usage ;;
esac
