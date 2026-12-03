"""Pytest configuration for loading environment variables."""

import subprocess
from collections.abc import Generator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from dotenv import load_dotenv

# Load .env file at module import time (before pytest collection)
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path, override=False)  # Don't override test values


@pytest.fixture(scope="session", autouse=True)
def load_env() -> None:
    """Ensure environment variables are loaded from .env file."""
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)  # Don't override test values


@pytest.fixture(autouse=True)
def mock_stdin_tty() -> Generator[MagicMock]:
    """Mock sys.stdin.isatty() to return True by default for all tests.

    This prevents stdin mode from activating unexpectedly in test environments.
    Tests that specifically want to test stdin mode should override this by
    patching sys.stdin with their own mock.
    """
    with patch("sys.stdin") as mock_stdin:
        mock_stdin.isatty.return_value = True
        yield mock_stdin


@pytest.fixture(scope="session")
def gpu_available() -> bool:
    """Check if GPU (CUDA) is available for testing.

    Returns:
        bool: True if CUDA GPU is available, False otherwise.
    """
    try:
        import torch

        return torch.cuda.is_available()
    except ImportError:
        return False


class FakeFFmpeg:
    """A stand-in for ffmpeg/ffprobe at the ``subprocess.run`` boundary.

    ffprobe answers with ``duration`` and whether the input ``has_audio``; ffmpeg writes its output file (the last
    argument) and succeeds, or, if set, ``fail_with`` stderr or ``hang`` past its timeout after a partial write.
    Every call is recorded in ``calls`` as ``(argv, kwargs)``.
    """

    def __init__(self) -> None:
        self.duration = 120.0
        self.has_audio = True
        self.fail_with: bytes | None = None
        self.hang = False
        self.calls: list[tuple[list[str], dict[str, Any]]] = []

    @property
    def ffmpeg_calls(self) -> list[tuple[list[str], dict[str, Any]]]:
        return [c for c in self.calls if c[0][0] == "ffmpeg"]

    def run(self, cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        self.calls.append((cmd, kwargs))
        if cmd[0] == "ffprobe":
            if "format=duration" in cmd:
                return SimpleNamespace(returncode=0, stdout=f"{self.duration}\n".encode(), stderr=b"")
            return SimpleNamespace(returncode=0, stdout=b"0\n" if self.has_audio else b"", stderr=b"")
        output = Path(cmd[-1].removeprefix("file:"))
        output.write_bytes(b"partial" if self.hang or self.fail_with else b"audio")
        if self.hang:
            raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
        if self.fail_with is not None:
            return SimpleNamespace(returncode=1, stdout=b"", stderr=self.fail_with)
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")


@pytest.fixture
def fake_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> Generator[FakeFFmpeg]:
    """Stub every ffmpeg/ffprobe process (see :class:`FakeFFmpeg`)."""
    monkeypatch.delenv("VTT_FFMPEG_TIMEOUT", raising=False)
    fake = FakeFFmpeg()
    with patch("subprocess.run", side_effect=fake.run):
        yield fake
