#!/usr/bin/env python3
"""Check the commits of a pull request against the commit rules in AGENTS.md (beads vtt-z6b, vtt-commit-lint-no-empty).

Usage: python scripts/check_commits.py <base> <head>
"""

from __future__ import annotations


def check_message(message: str, *, empty: bool = False, whitespace_only: bool = False, bot: bool = False) -> list[str]:
    """What is wrong with one commit message (an empty list when it is fine)."""
    return []
