#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass


TAG_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
SUBJECT_PATTERN = re.compile(
    r"^(?P<type>build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)"
    r"(?:\([^)]+\))?(?P<breaking>!)?: "
)


@dataclass(frozen=True)
class ReleaseDecision:
    base_tag: str
    bump: str
    version: str
    release_required: bool


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def get_latest_tag() -> str:
    try:
        return git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*")
    except subprocess.CalledProcessError:
        return ""


def get_commit_messages(base_tag: str) -> list[str]:
    revision_range = f"{base_tag}..HEAD" if base_tag else "HEAD"
    output = git("log", "--format=%s%n%b%x1e", revision_range)
    if not output:
      return []
    return [chunk.strip() for chunk in output.split("\x1e") if chunk.strip()]


def classify_bump(messages: list[str]) -> str:
    highest = "none"
    order = {"none": 0, "patch": 1, "minor": 2, "major": 3}

    for message in messages:
        subject = message.splitlines()[0]
        match = SUBJECT_PATTERN.match(subject)
        if not match:
            continue

        bump = "none"
        commit_type = match.group("type")
        if match.group("breaking") or "BREAKING CHANGE:" in message:
            bump = "major"
        elif commit_type == "feat":
            bump = "minor"
        elif commit_type in {"fix", "perf", "revert"}:
            bump = "patch"

        if order[bump] > order[highest]:
            highest = bump

    return highest


def bump_version(base_tag: str, bump: str) -> str:
    if base_tag:
        match = TAG_PATTERN.match(base_tag)
        if not match:
            raise SystemExit(f"Latest tag is not SemVer-compatible: {base_tag}")
        major, minor, patch = map(int, match.groups())
    else:
        major, minor, patch = 0, 0, 0

    if bump == "major":
        major += 1
        minor = 0
        patch = 0
    elif bump == "minor":
        minor += 1
        patch = 0
    elif bump == "patch":
        patch += 1

    return f"v{major}.{minor}.{patch}"


def decide_release() -> ReleaseDecision:
    base_tag = get_latest_tag()
    messages = get_commit_messages(base_tag)
    bump = classify_bump(messages)
    if bump == "none":
        return ReleaseDecision(
            base_tag=base_tag,
            bump=bump,
            version="",
            release_required=False,
        )

    return ReleaseDecision(
        base_tag=base_tag,
        bump=bump,
        version=bump_version(base_tag, bump),
        release_required=True,
    )


def write_github_output(decision: ReleaseDecision, path: str) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"base_tag={decision.base_tag}\n")
        handle.write(f"bump={decision.bump}\n")
        handle.write(f"version={decision.version}\n")
        handle.write(f"release_required={'true' if decision.release_required else 'false'}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--github-output", help="Path to the GitHub output file")
    args = parser.parse_args()

    decision = decide_release()

    if args.github_output:
        write_github_output(decision, args.github_output)

    if decision.release_required:
        print(
            f"Next release: {decision.version} "
            f"(bump={decision.bump}, base={decision.base_tag or 'none'})"
        )
    else:
        print(f"No release bump detected since {decision.base_tag or 'repository start'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
