"""Tests for the bounded ffmpeg / ffprobe runner."""

import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from vtt_transcribe.ffmpeg import FFmpegError, FFmpegTimeoutError, media_arg, run_ffmpeg

CMD = ["ffmpeg", "-nostdin", "-i", "file:in.mp3", "out.wav"]


def _ok(stdout: bytes = b"") -> SimpleNamespace:
    return SimpleNamespace(returncode=0, stdout=stdout, stderr=b"")


class TestMediaArg:
    def test_prefixes_file_protocol(self) -> None:
        assert media_arg(Path("a/b.mp3")) == "file:a/b.mp3"

    def test_leading_dash_is_not_an_option(self) -> None:
        assert media_arg(Path("-evil.mp3")) == "file:-evil.mp3"


class TestRunFfmpeg:
    def test_passes_an_argument_list_with_timeout_and_no_shell(self) -> None:
        with patch("subprocess.run", return_value=_ok(b"pcm")) as run:
            proc = run_ffmpeg(CMD, timeout=12.5, action="decode audio")
        assert proc.stdout == b"pcm"
        args, kwargs = run.call_args
        assert args == (CMD,)
        assert kwargs["timeout"] == 12.5
        assert kwargs.get("shell", False) is False
        assert kwargs["stdin"] == subprocess.DEVNULL

    def test_timeout_raises_typed_error(self) -> None:
        with (
            patch("subprocess.run", side_effect=subprocess.TimeoutExpired(CMD, 3)),
            pytest.raises(FFmpegTimeoutError, match=r"decode audio.*timed out after 3s") as err,
        ):
            run_ffmpeg(CMD, timeout=3, action="decode audio")
        assert err.value.cmd == CMD
        assert err.value.timeout == 3

    def test_timeout_is_an_ffmpeg_error(self) -> None:
        assert issubclass(FFmpegTimeoutError, FFmpegError)
        assert issubclass(FFmpegError, RuntimeError)

    def test_non_zero_exit_raises_with_stderr(self) -> None:
        proc = SimpleNamespace(returncode=1, stdout=b"", stderr=b"Invalid data found")
        with (
            patch("subprocess.run", return_value=proc),
            pytest.raises(FFmpegError, match="Failed to decode audio: Invalid data found") as err,
        ):
            run_ffmpeg(CMD, timeout=3, action="decode audio")
        assert not isinstance(err.value, FFmpegTimeoutError)

    def test_text_stderr_is_accepted(self) -> None:
        proc = SimpleNamespace(returncode=1, stdout="", stderr="bad input")
        with patch("subprocess.run", return_value=proc), pytest.raises(FFmpegError, match="bad input"):
            run_ffmpeg(CMD, timeout=3, action="decode audio")

    def test_output_removed_on_timeout(self, tmp_path: Path) -> None:
        out = tmp_path / "out.wav"

        def partial_write(*_a: object, **_k: object) -> None:
            out.write_bytes(b"partial")
            raise subprocess.TimeoutExpired(CMD, 1)

        with patch("subprocess.run", side_effect=partial_write), pytest.raises(FFmpegTimeoutError):
            run_ffmpeg(CMD, timeout=1, action="convert", output=out)
        assert not out.exists()

    def test_output_removed_on_failure(self, tmp_path: Path) -> None:
        out = tmp_path / "out.wav"
        out.write_bytes(b"partial")
        with (
            patch("subprocess.run", return_value=SimpleNamespace(returncode=1, stdout=b"", stderr=b"x")),
            pytest.raises(FFmpegError),
        ):
            run_ffmpeg(CMD, timeout=1, action="convert", output=out)
        assert not out.exists()

    def test_output_removed_on_unexpected_error(self, tmp_path: Path) -> None:
        out = tmp_path / "out.wav"
        out.write_bytes(b"partial")
        with patch("subprocess.run", side_effect=KeyboardInterrupt), pytest.raises(KeyboardInterrupt):
            run_ffmpeg(CMD, timeout=1, action="convert", output=out)
        assert not out.exists()

    def test_output_kept_on_success(self, tmp_path: Path) -> None:
        out = tmp_path / "out.wav"
        out.write_bytes(b"done")
        with patch("subprocess.run", return_value=_ok()):
            run_ffmpeg(CMD, timeout=1, action="convert", output=out)
        assert out.read_bytes() == b"done"

    def test_missing_binary_raises_ffmpeg_error(self) -> None:
        with (
            patch("subprocess.run", side_effect=FileNotFoundError("ffmpeg")),
            pytest.raises(FFmpegError, match="ffmpeg is not installed"),
        ):
            run_ffmpeg(CMD, timeout=1, action="convert")
