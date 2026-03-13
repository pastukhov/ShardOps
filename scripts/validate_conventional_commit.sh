#!/usr/bin/env bash

set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  scripts/validate_conventional_commit.sh <commit-message-file>
  scripts/validate_conventional_commit.sh --message "<commit subject>"

Valid examples:
  feat: add release tagging workflow
  fix(api): handle missing approval request
  refactor(ui)!: rename task card props
EOF
}

if [[ $# -eq 0 ]]; then
  usage >&2
  exit 1
fi

if [[ "${1:-}" == "--message" ]]; then
  if [[ $# -ne 2 ]]; then
    usage >&2
    exit 1
  fi
  message="$2"
else
  if [[ $# -ne 1 ]]; then
    usage >&2
    exit 1
  fi

  if [[ ! -f "$1" ]]; then
    echo "commit message file not found: $1" >&2
    exit 1
  fi

  message="$(<"$1")"
fi

subject="$(printf '%s\n' "$message" | head -n 1 | tr -d '\r')"
pattern='^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)(\([a-z0-9._/-]+\))?(!)?: .+'

if [[ "$subject" =~ $pattern ]]; then
  exit 0
fi

cat >&2 <<EOF
Invalid Conventional Commit subject:
  $subject

Expected format:
  <type>(optional-scope)!: <description>

Allowed types:
  build, chore, ci, docs, feat, fix, perf, refactor, revert, style, test
EOF
exit 1
