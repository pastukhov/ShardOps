#!/usr/bin/env bash

set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  scripts/enforce_github_branch_protection.sh [options]

Options:
  --repo <owner/repo>             Override repository detected from origin
  --branch <name>                 Override default branch detected from GitHub
  --check <context>               Required check context (repeatable)
  --required-approvals <number>   Required approvals for PR merge (default: 0)
  --dry-run                       Print payload without applying

Solo-developer default:
  PR is still required, but required approvals default to 0.
EOF
}

repo=""
branch=""
dry_run="false"
required_approvals="0"
declare -a checks=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      repo="$2"
      shift 2
      ;;
    --branch)
      branch="$2"
      shift 2
      ;;
    --check)
      checks+=("$2")
      shift 2
      ;;
    --required-approvals)
      required_approvals="$2"
      shift 2
      ;;
    --dry-run)
      dry_run="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI is required" >&2
  exit 1
fi

if [[ -z "$repo" ]]; then
  remote_url="$(git remote get-url origin)"
  if [[ "$remote_url" =~ github\.com[:/]([^/]+/[^/.]+)(\.git)?$ ]]; then
    repo="${BASH_REMATCH[1]}"
  else
    echo "Could not derive GitHub repository from origin: $remote_url" >&2
    exit 1
  fi
fi

if [[ -z "$branch" ]]; then
  branch="$(gh repo view "$repo" --json defaultBranchRef -q '.defaultBranchRef.name')"
fi

if [[ ${#checks[@]} -eq 0 ]]; then
  mapfile -t checks < <(
    gh api "repos/$repo/commits/$branch/check-runs" \
      --jq '.check_runs[].name' 2>/dev/null | sort -u
  )
fi

if [[ ${#checks[@]} -eq 0 ]]; then
  echo "No check contexts detected for $repo:$branch." >&2
  echo "Pass explicit --check values after the CI workflow lands on GitHub." >&2
  exit 1
fi

contexts_json="$(
  printf '%s\n' "${checks[@]}" | python3 -c 'import json,sys; print(json.dumps([line.strip() for line in sys.stdin if line.strip()]))'
)"

payload="$(
  python3 - "$required_approvals" "$contexts_json" <<'PY'
import json
import sys

required_approvals = int(sys.argv[1])
contexts = json.loads(sys.argv[2])

payload = {
    "required_status_checks": {
        "strict": True,
        "contexts": contexts,
    },
    "enforce_admins": False,
    "required_pull_request_reviews": {
        "dismiss_stale_reviews": False,
        "require_code_owner_reviews": False,
        "required_approving_review_count": required_approvals,
    },
    "restrictions": None,
    "required_linear_history": True,
    "allow_force_pushes": False,
    "allow_deletions": False,
    "block_creations": False,
    "required_conversation_resolution": False,
    "lock_branch": False,
    "allow_fork_syncing": True,
}
print(json.dumps(payload))
PY
)"

echo "Repository: $repo"
echo "Branch: $branch"
echo "Required approvals: $required_approvals"
echo "Required checks:"
printf '  - %s\n' "${checks[@]}"

if [[ "$dry_run" == "true" ]]; then
  echo "Dry run payload:"
  echo "$payload"
  exit 0
fi

gh api \
  --method PUT \
  -H "Accept: application/vnd.github+json" \
  "repos/$repo/branches/$branch/protection" \
  --input - <<<"$payload" >/dev/null

echo "Branch protection applied to $repo:$branch"
