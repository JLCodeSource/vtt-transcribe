"""Bounded ffmpeg / ffprobe calls."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any


class FFmpegError(RuntimeError):
    """An ffmpeg or ffprobe call failed."""


class FFmpegTimeoutError(FFmpegError):
    """An ffmpeg or ffprobe call ran past its timeout and was killed."""


def media_arg(path: Path) -> str:
    raise NotImplementedError


def run_ffmpeg(args: Sequence[str], *, timeout: float, action: str, output: Path | None = None) -> Any:
    raise NotImplementedError
