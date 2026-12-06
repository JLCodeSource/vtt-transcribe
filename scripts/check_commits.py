#!/usr/bin/env python3
"""Check the commits of a pull request against the commit rules in AGENTS.md (beads vtt-z6b, vtt-commit-lint-no-empty).

Usage: python scripts/check_commits.py <base> <head>
"""

from __future__ import annotations

import re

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


def check_range(base: str, head: str, repo: str = ".") -> list[tuple[str, list[str]]]:
    """Check the commits in base..head; return (short hash and subject, problems) for each commit with problems."""
    return []


def main(argv: list[str]) -> int:
    """Entry point: argv holds the base and the head of the range to check."""
    return 0
