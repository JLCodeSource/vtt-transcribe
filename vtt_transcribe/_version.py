"""Version string helpers."""

import re

_SHA_RE = re.compile(r"[0-9a-fA-F]{7,40}")
_SHORT_SHA_LEN = 7


def with_git_sha(base: str, sha: str | None) -> str:
    """Return ``base`` with the short git SHA appended as a PEP 440 local version."""
    sha = (sha or "").strip()
    if not _SHA_RE.fullmatch(sha):
        return base
    return f"{base}+{sha[:_SHORT_SHA_LEN].lower()}"
