"""Tests for version handling."""

import subprocess
import sys
from importlib.metadata import PackageNotFoundError
from unittest.mock import patch


def test_version_when_package_installed() -> None:
    """Should retrieve version from package metadata when installed."""
    import vtt_transcribe

    # When installed normally, __version__ should be a valid version string
    assert vtt_transcribe.__version__ is not None
    assert isinstance(vtt_transcribe.__version__, str)


def test_version_when_package_not_found() -> None:
    """Should fall back to 'unknown' when package not found."""
    # Mock the version function to raise PackageNotFoundError
    with patch("importlib.metadata.version", side_effect=PackageNotFoundError):
        # Force re-import to trigger the except block
        import importlib

        import vtt_transcribe

        importlib.reload(vtt_transcribe)

        assert vtt_transcribe.__version__ == "unknown"


def test_version_flag_long() -> None:
    """Should display version with --version flag."""
    result = subprocess.run(
        [sys.executable, "-m", "vtt_transcribe.main", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    # Check that version is displayed (format: "program version" - two space-separated parts)
    # Note: This assumes neither program name nor version contains spaces
    output_parts = result.stdout.strip().split()
    assert len(output_parts) == 2, f"Version output should have program name and version, got: {result.stdout.strip()}"
    version = output_parts[1]  # Second part should be the version
    assert "." in version or version == "unknown", f"Expected version format with dots or 'unknown', got: {version}"


def test_version_flag_short() -> None:
    """Should display version with -v flag."""
    result = subprocess.run(
        [sys.executable, "-m", "vtt_transcribe.main", "-v"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    # Check that version is displayed (format: "program version" - two space-separated parts)
    # Note: This assumes neither program name nor version contains spaces
    output_parts = result.stdout.strip().split()
    assert len(output_parts) == 2, f"Version output should have program name and version, got: {result.stdout.strip()}"
    version = output_parts[1]  # Second part should be the version
    assert "." in version or version == "unknown", f"Expected version format with dots or 'unknown', got: {version}"


def test_with_git_sha_appends_short_sha_as_local_version() -> None:
    """A build SHA is shortened to 7 chars and appended as a local version."""
    from vtt_transcribe._version import with_git_sha

    assert with_git_sha("0.6.2", "0123456789abcdef0123456789abcdef01234567") == "0.6.2+0123456"


def test_with_git_sha_ignores_missing_or_blank_sha() -> None:
    """No SHA (a normal install) leaves the version untouched."""
    from vtt_transcribe._version import with_git_sha

    assert with_git_sha("0.6.2", None) == "0.6.2"
    assert with_git_sha("0.6.2", "  ") == "0.6.2"


def test_with_git_sha_rejects_non_hex_sha() -> None:
    """A malformed SHA must not leak into the version string."""
    from vtt_transcribe._version import with_git_sha

    assert with_git_sha("0.6.2", "not a sha!") == "0.6.2"


def test_dunder_version_uses_vtt_git_sha_env(monkeypatch) -> None:  # noqa: ANN001
    """VTT_GIT_SHA at import time shows up in __version__."""
    import importlib

    import vtt_transcribe

    monkeypatch.setenv("VTT_GIT_SHA", "abcdef1234567890")
    try:
        importlib.reload(vtt_transcribe)
        assert vtt_transcribe.__version__.endswith("+abcdef1")
    finally:
        monkeypatch.delenv("VTT_GIT_SHA")
        importlib.reload(vtt_transcribe)
