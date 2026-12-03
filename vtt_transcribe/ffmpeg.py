"""Bounded ffmpeg / ffprobe calls.

Every ffmpeg or ffprobe process vtt starts goes through :func:`run_ffmpeg`: an argument list (never a shell string),
a timeout after which the process is killed, typed errors, and removal of any partial output file on failure.
"""

import subprocess
from collections.abc import Sequence
from pathlib import Path

PROBE_TIMEOUT = 30.0
DEFAULT_TIMEOUT = 600.0
TIMEOUT_ENV = "VTT_FFMPEG_TIMEOUT"


class FFmpegError(RuntimeError):
    """An ffmpeg or ffprobe call failed."""


class FFmpegTimeoutError(FFmpegError):
    """An ffmpeg or ffprobe call ran past its timeout and was killed."""

    def __init__(self, message: str, cmd: list[str], timeout: float) -> None:
        super().__init__(message)
        self.cmd = cmd
        self.timeout = timeout


def media_arg(path: Path) -> str:
    """Return ``path`` as an ffmpeg input/output argument that can't be read as an option or a protocol."""
    return f"file:{path}"


def run_ffmpeg(
    args: Sequence[str], *, timeout: float, action: str, output: Path | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Run an ffmpeg/ffprobe argument list, killed after ``timeout`` seconds.

    Args:
        args: The command as an argument list (``args[0]`` is the binary).
        timeout: Seconds before the process is killed and :class:`FFmpegTimeoutError` is raised.
        action: What the call does, for error messages ("convert to WAV").
        output: A file the call writes; removed if the call fails, times out or is interrupted.
    """
    cmd = list(args)
    try:
        proc = subprocess.run(  # noqa: S603 - argument list, no shell
            cmd, capture_output=True, timeout=timeout, check=False, stdin=subprocess.DEVNULL
        )
    except subprocess.TimeoutExpired as e:
        _remove(output)
        msg = f"{action}: {cmd[0]} timed out after {timeout:g}s and was killed"
        raise FFmpegTimeoutError(msg, cmd, timeout) from e
    except FileNotFoundError as e:
        _remove(output)
        msg = f"Failed to {action}: {cmd[0]} is not installed or not in PATH"
        raise FFmpegError(msg) from e
    except BaseException:
        _remove(output)
        raise
    if proc.returncode != 0:
        _remove(output)
        stderr = proc.stderr if isinstance(proc.stderr, str) else proc.stderr.decode(errors="replace")
        msg = f"Failed to {action}: {stderr.strip()}"
        raise FFmpegError(msg)
    return proc


def _remove(path: Path | None) -> None:
    if path is not None:
        path.unlink(missing_ok=True)


def ffmpeg_timeout(duration: float | None) -> float:
    raise NotImplementedError


def probe_duration(path: Path) -> float:
    raise NotImplementedError


def has_audio_stream(path: Path) -> bool:
    raise NotImplementedError


def timeout_for(path: Path) -> float:
    raise NotImplementedError
