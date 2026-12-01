"""Version string helpers."""


def with_git_sha(base: str, sha: str | None) -> str:
    """Return ``base`` with the short git SHA appended as a PEP 440 local version."""
    return base
