# TBD + SemVer Governance

This repository uses trunk-based development with one long-lived branch: `main`.

## Required workflow

1. Create every task branch from the latest `origin/main`.
2. Open a pull request back into `main`.
3. Wait for all required checks to pass.
4. Merge only through the pull request.
5. Delete the task branch after merge.

Direct pushes to `main` are out of policy.

## Solo-developer exception

This repository is maintained by a single developer. Because of that:

1. Pull requests are still mandatory.
2. Passing checks are still mandatory.
3. Manual approvals are not required.
4. Branch protection should be applied with `--required-approvals 0`.

This keeps reviewability and CI gating without introducing fake approval ceremony.

## Commit rules

All commits must follow Conventional Commits.

Examples:

- `feat: add release tagging workflow`
- `fix(api): return localized error detail`
- `refactor(ui)!: rename task context payload`

Install the local commit hook:

```bash
scripts/install_git_hooks.sh
```

Validate a message manually:

```bash
scripts/validate_conventional_commit.sh --message "feat: add PR CI workflow"
```

## CI and release flow

1. `pr-ci` validates commit subjects and runs backend, frontend, and MCP tests.
2. `version-tag` runs after merges to `main`.
3. The next SemVer tag is computed from Conventional Commits since the previous tag.
4. `release` runs on tag push, builds Docker images, and publishes release artifacts to GitHub Releases.

## Branch protection

After the workflows are present on GitHub, apply protection:

```bash
scripts/enforce_github_branch_protection.sh \
  --check conventional-commits \
  --check backend-tests \
  --check frontend-tests \
  --check mcp-tests \
  --required-approvals 0
```

Use `--dry-run` first if you want to inspect the payload.
