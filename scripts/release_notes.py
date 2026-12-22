#!/usr/bin/env python3
"""Generate GitHub Release notes from Conventional Commits. Python standard library only."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
import sys

COMMIT_PATTERN = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]+)\))?!?:\s*(?P<summary>.+)$"
)
SECTION_BY_TYPE = {
    "feat": "新功能",
    "fix": "问题修复",
    "perf": "性能优化",
}
SECTION_ORDER = ("新功能", "问题修复", "性能优化", "其他更新")
FALLBACK_SECTION = "其他更新"


@dataclass(frozen=True)
class Commit:
    short_hash: str
    subject: str


def format_commit(commit: Commit) -> tuple[str, str]:
    subject = commit.subject.strip()
    match = COMMIT_PATTERN.match(subject)
    if match is None:
        return FALLBACK_SECTION, f"- {subject} (`{commit.short_hash}`)"
    section = SECTION_BY_TYPE.get(match.group("type").lower(), FALLBACK_SECTION)
    scope = match.group("scope")
    summary = match.group("summary").strip()
    highlighted = f"**{scope}**: {summary}" if scope else summary
    return section, f"- {highlighted} (`{commit.short_hash}`)"


def generate_release_notes(
    commits: list[Commit],
    *,
    version: str,
    previous_tag: str = "",
    repository: str = "",
) -> str:
    grouped: dict[str, list[str]] = {section: [] for section in SECTION_ORDER}
    for commit in commits:
        section, entry = format_commit(commit)
        grouped[section].append(entry)

    blocks = [
        f"### {section}\n\n" + "\n".join(grouped[section])
        for section in SECTION_ORDER
        if grouped[section]
    ]
    if repository and previous_tag and version:
        blocks.append(
            f"**完整变更**：[{previous_tag}...{version}]"
            f"(https://github.com/{repository}/compare/{previous_tag}...{version})"
        )
    if not blocks:
        blocks.append("本次发布没有新的提交。")
    return "\n\n".join(blocks) + "\n"


def collect_commits(previous_tag: str, to_ref: str) -> list[Commit]:
    revision = f"{previous_tag}..{to_ref}" if previous_tag else to_ref
    result = subprocess.run(
        ["git", "log", "--no-merges", "--format=%h%x1f%s%x1e", revision],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    commits: list[Commit] = []
    for record in result.stdout.split("\x1e"):
        record = record.strip("\r\n")
        if not record:
            continue
        short_hash, separator, subject = record.partition("\x1f")
        if not separator:
            continue
        commits.append(Commit(short_hash=short_hash, subject=subject))
    return commits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Release version being published.")
    parser.add_argument(
        "--previous-tag",
        default="",
        help="Previous release tag; omit to include the full history.",
    )
    parser.add_argument(
        "--to-ref",
        default="HEAD",
        help="Commit or ref included as the release target.",
    )
    parser.add_argument(
        "--repository",
        default=os.getenv("GITHUB_REPOSITORY", ""),
        help="owner/name used for the compare link.",
    )
    parser.add_argument("--output", required=True, help="Markdown file to write.")
    args = parser.parse_args(argv)

    commits = collect_commits(args.previous_tag, args.to_ref)
    body = generate_release_notes(
        commits,
        version=args.version,
        previous_tag=args.previous_tag,
        repository=args.repository,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(body, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
