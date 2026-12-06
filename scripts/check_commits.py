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


def check_message(message: str, *, empty: bool = False, whitespace_only: bool = False, bot: bool = False) -> list[str]:
    """What is wrong with one commit message (an empty list when it is fine).

    EMPTY: the commit changes no file. WHITESPACE_ONLY: it changes only whitespace. BOT: a dependency bot wrote it.
    """
    lines = message.splitlines()
    subject = lines[0].rstrip() if lines else ""
    if subject.startswith(("Merge ", 'Revert "')):
        return []
    problems: list[str] = []
    match = _SUBJECT.match(subject)
    if not bot:
        if match is None:
            problems.append(f"subject must be '<type>[(scope)]: <what>' with type one of {', '.join(TYPES)}")
        else:
            what = match.group("what").lower().rstrip(". ")
            if what in VAGUE or re.match(r"wip\b", what):
                problems.append("subject is vague (WIP, fix stuff, misc, update): say what changed")
        if match is None and re.match(r"wip\b", subject, re.IGNORECASE):
            problems.append("subject is vague (WIP, fix stuff, misc, update): say what changed")
        if len(subject) > MAX_SUBJECT:
            problems.append(f"subject is {len(subject)} characters; at most {MAX_SUBJECT}")
        if match is not None and match.group("type") in BEAD_TYPES and not _FOOTER.search(message):
            problems.append("a feat, fix, test or refactor commit needs a 'Bead: <bead id>' footer line")
    is_refactor = match is not None and match.group("type") == "refactor"
    if empty:
        kind = "an empty refactor: commit" if is_refactor else "an empty commit"
        problems.append(f"{kind} (no file changes): a refactor fixes something real, never --allow-empty")
    elif whitespace_only and is_refactor:
        problems.append("a refactor: commit that only changes whitespace: fix something real")
    return problems
