"""Guard the pytest warning policy: warnings are errors, and every exception is justified."""

import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def _filters() -> list[str]:
    config = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    return list(config["tool"]["pytest"]["ini_options"]["filterwarnings"])


def test_warnings_are_errors_by_default() -> None:
    """`error` comes first, so every later (more specific) entry can only relax it."""
    assert _filters()[0] == "error"


def test_every_ignored_warning_is_justified() -> None:
    """Each `ignore` entry has a comment line directly above it saying why it is filtered."""
    lines = PYPROJECT.read_text(encoding="utf-8").splitlines()
    ignored = [f for f in _filters() if f != "error"]
    assert ignored, "expected the pyannote filters to be present"
    for entry in ignored:
        index = next(i for i, line in enumerate(lines) if f'"{entry}"' in line)
        assert lines[index - 1].strip().startswith("#"), f"no justification comment above {entry!r}"
