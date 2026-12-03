"""Bounded ffmpeg calls.

Every ffmpeg process vtt starts (conversions and probes alike) goes through :func:`run_ffmpeg`: an argument list
(never a shell string), a timeout after which the process is killed, typed errors, and removal of any partial output
file on failure.
"""

import math
import os
import re
import subprocess
from collections.abc import Sequence
from pathlib import Path

PROBE_TIMEOUT = 30.0  # a probe reads headers only
DEFAULT_TIMEOUT = 600.0  # conversions whose input duration is unknown
MIN_TIMEOUT = 60.0
BASE_TIMEOUT = 30.0
SECONDS_PER_MEDIA_SECOND = 1.0  # decoding runs far faster than real time, so real time is generous
FFMPEG = "ffmpeg"  # the one binary name core runs; found on PATH only
TIMEOUT_ENV = "VTT_FFMPEG_TIMEOUT"  # optional ceiling, in seconds, on every ffmpeg call


class FFmpegError(RuntimeError):
    """An ffmpeg call failed."""


class FFmpegTimeoutError(FFmpegError):
    """An ffmpeg call ran past its timeout and was killed."""

    def __init__(self, message: str, cmd: list[str], timeout: float) -> None:
        super().__init__(message)
        self.cmd = cmd
        self.timeout = timeout


def media_arg(path: Path) -> str:
    """Return ``path`` as an ffmpeg input/output argument that can't be read as an option or a protocol."""
    return f"file:{path}"


def ffmpeg_command(*args: str) -> list[str]:
    """``ffmpeg`` with stdin disabled and only errors logged, followed by ``args``."""
    return [FFMPEG, "-nostdin", "-v", "error", *args]


def run_ffmpeg(
    args: Sequence[str], *, timeout: float, action: str, output: Path | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Run an ffmpeg argument list, killed after ``timeout`` seconds.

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
        msg = f"Failed to {action}: {_text(proc.stderr).strip()}"
        raise FFmpegError(msg)
    return proc


def _text(data: bytes | str) -> str:
    """Process output as text (test doubles sometimes hand back str)."""
    return data if isinstance(data, str) else data.decode(errors="replace")


def _remove(path: Path | None) -> None:
    if path is not None:
        path.unlink(missing_ok=True)


def ffmpeg_timeout(duration: float | None) -> float:
    """Timeout for converting an input of ``duration`` seconds (None if unknown), capped by ``VTT_FFMPEG_TIMEOUT``."""
    timeout = DEFAULT_TIMEOUT if duration is None else max(MIN_TIMEOUT, BASE_TIMEOUT + SECONDS_PER_MEDIA_SECOND * duration)
    return _capped(timeout)


def _capped(timeout: float) -> float:
    raw = os.environ.get(TIMEOUT_ENV)
    if raw is None:
        return timeout
    try:
        ceiling = float(raw)
    except ValueError:
        ceiling = math.nan
    if not math.isfinite(ceiling) or ceiling <= 0:
        msg = f"{TIMEOUT_ENV} must be a positive number of seconds, got {raw!r}"
        raise ValueError(msg)
    return min(timeout, ceiling)


_DURATION = re.compile(r"^\s*Duration: (\d+):(\d{2}):(\d{2}(?:\.\d+)?)", re.MULTILINE)
_AUDIO_STREAM = re.compile(r"^\s*Stream #\d+:\d+\S*: Audio:", re.MULTILINE)


def _probe(path: Path, action: str) -> str:
    """The input section of what ffmpeg reports about ``path``, from a bounded call that decodes nothing.

    ffmpeg itself is used, not ffprobe, because some deployments (the server image) ship only a static ffmpeg.
    """
    cmd = [FFMPEG, "-nostdin", "-hide_banner", "-i", media_arg(path), "-t", "0", "-f", "null", "-"]
    proc = run_ffmpeg(cmd, timeout=_capped(PROBE_TIMEOUT), action=action)
    return _text(proc.stderr).split("Stream mapping:", 1)[0].split("Output #", 1)[0]


def probe_duration(path: Path) -> float:
    """Duration of ``path`` in seconds, read by a bounded ffmpeg probe."""
    match = _DURATION.search(_probe(path, "probe duration"))
    if match is None:
        msg = f"Failed to probe duration of {path}: ffmpeg reported none"
        raise FFmpegError(msg)
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def has_audio_stream(path: Path) -> bool:
    """True if ``path`` has at least one audio stream, read by a bounded ffmpeg probe."""
    return _AUDIO_STREAM.search(_probe(path, "probe audio streams")) is not None


def timeout_for(path: Path) -> float:
    """Timeout for converting ``path``, scaled to its probed duration.

    Falls back to the default when the probe can't read a duration (the conversion will report the real error), but a
    probe that times out is raised: the input is already misbehaving.
    """
    try:
        duration: float | None = probe_duration(path)
    except FFmpegTimeoutError:
        raise
    except FFmpegError:
        duration = None
    return ffmpeg_timeout(duration)
