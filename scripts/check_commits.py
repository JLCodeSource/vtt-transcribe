#!/usr/bin/env python3
"""Check the commits of a pull request against the commit rules in AGENTS.md (beads vtt-z6b, vtt-commit-lint-no-empty).

Usage: python scripts/check_commits.py <base> <head>
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys

TYPES = ("feat", "fix", "test", "refactor", "docs", "chore", "ci", "deps", "build", "perf", "style", "revert")
BEAD_TYPES = ("feat", "fix", "test", "refactor")
MAX_SUBJECT = 72
VAGUE = {
    "wip",
    "misc",
    "miscellaneous",
    "update",
    "updates",
    "stuff",
    "fix stuff",
    "fixes",
    "changes",
    "address review",
    "address review comments",
}

_SUBJECT = re.compile(rf"^(?P<type>{'|'.join(TYPES)})(?:\([^()\s]+\))?!?: (?P<what>\S.*)$")
_BEAD_ID = r"[a-z][a-z0-9]*-[A-Za-z0-9._-]+"
_FOOTER = re.compile(rf"^Bead: {_BEAD_ID}(?:, {_BEAD_ID})*$", re.MULTILINE)


def _is_vague(text: str) -> bool:
    """Whether TEXT (a subject or what follows its type) says nothing: WIP, fix stuff, misc, update."""
    text = text.lower().rstrip(". ")
    return text in VAGUE or re.match(r"wip\b", text) is not None


def _subject_problems(subject: str, match: re.Match[str] | None) -> list[str]:
    """What is wrong with a subject line on its own. MATCH is the result of matching it against _SUBJECT."""
    problems: list[str] = []
    if match is None:
        problems.append(f"subject must be '<type>[(scope)]: <what>' with type one of {', '.join(TYPES)}")
    if _is_vague(subject if match is None else match.group("what")):
        problems.append("subject is vague (WIP, fix stuff, misc, update): say what changed")
    if len(subject) > MAX_SUBJECT:
        problems.append(f"subject is {len(subject)} characters; at most {MAX_SUBJECT}")
    return problems


def _diff_problems(kind: str, *, empty: bool, whitespace_only: bool) -> list[str]:
    """What is wrong with the diff of a commit of type KIND."""
    if empty:
        what = "an empty refactor: commit" if kind == "refactor" else "an empty commit"
        return [f"{what} (no file changes): a refactor fixes something real, never --allow-empty"]
    if whitespace_only and kind == "refactor":
        return ["a refactor: commit that only changes whitespace: fix something real"]
    return []


def check_message(message: str, *, empty: bool = False, whitespace_only: bool = False, bot: bool = False) -> list[str]:
    """What is wrong with one commit message (an empty list when it is fine).

    EMPTY: the commit changes no file. WHITESPACE_ONLY: it changes only whitespace. BOT: a dependency bot wrote it.
    """
    lines = message.splitlines()
    subject = lines[0].rstrip() if lines else ""
    if subject.startswith(("Merge ", 'Revert "')):
        return []
    match = _SUBJECT.match(subject)
    kind = match.group("type") if match else ""
    problems: list[str] = [] if bot else _subject_problems(subject, match)
    if not bot and kind in BEAD_TYPES and not _FOOTER.search(message):
        problems.append("a feat, fix, test or refactor commit needs a 'Bead: <bead id>' footer line")
    return problems + _diff_problems(kind, empty=empty, whitespace_only=whitespace_only)


def _git(repo: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run git in REPO and return the finished process; the caller reads the exit status."""
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=False)  # noqa: S603, S607


def _commits(base: str, head: str, repo: str) -> list[tuple[str, str, str]]:
    """(hash, author name, message) of each commit base..head adds, oldest first, merge commits left out."""
    log = _git(repo, "log", "--no-merges", "--reverse", "-z", "--format=%H%x1f%an%x1f%B", f"{base}..{head}")
    if log.returncode != 0:
        raise RuntimeError(log.stderr.strip() or f"git log {base}..{head} failed")
    commits: list[tuple[str, str, str]] = []
    for entry in filter(str.strip, log.stdout.split("\0")):
        sha, author, message = entry.split("\x1f", 2)
        commits.append((sha.strip(), author, message))
    return commits


def _diff_kind(repo: str, sha: str) -> tuple[bool, bool]:
    """(the commit changes no file, it changes only whitespace and blank lines) for commit SHA."""
    changed = _git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", sha).stdout.strip()
    if not changed:
        return True, False
    same = _git(repo, "diff-tree", "--root", "-r", "-w", "--ignore-blank-lines", "--quiet", sha).returncode == 0
    return False, same


def check_range(base: str, head: str, repo: str = ".") -> list[tuple[str, list[str]]]:
    """Check the commits in base..head; return (short hash and subject, problems) for each commit with problems.

    Only the commits the range adds are looked at, never history before BASE, and merge commits are skipped.
    """
    results: list[tuple[str, list[str]]] = []
    for sha, author, message in _commits(base, head, repo):
        empty, whitespace_only = _diff_kind(repo, sha)
        bot = author == "dependabot[bot]"
        problems = check_message(message, empty=empty, whitespace_only=whitespace_only, bot=bot)
        if problems:
            subject = message.strip().splitlines()[0] if message.strip() else ""
            results.append((f"{sha[:7]} {subject}", problems))
    return results


def main(argv: list[str]) -> int:
    """Entry point: argv holds the base and the head of the range to check. Exit 1 when a commit breaks a rule."""
    parser = argparse.ArgumentParser(description="Check the commits in base..head against the AGENTS.md commit rules.")
    parser.add_argument("base", help="the branch or commit the pull request goes into")
    parser.add_argument("head", help="the last commit of the pull request")
    parser.add_argument("--repo", default=".", help="the repository to look in (default: the current directory)")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        failures = check_range(args.base, args.head, args.repo)
    except RuntimeError as error:
        print(f"commit check could not read the range: {error}", file=sys.stderr)
        return 2
    for label, problems in failures:
        print(f"commit {label}", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
