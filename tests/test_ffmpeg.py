"""Tests for the bounded ffmpeg runner, timeouts and probes."""

import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tests.conftest import ffmpeg_info
from vtt_transcribe.ffmpeg import (
    DEFAULT_TIMEOUT,
    PROBE_TIMEOUT,
    TIMEOUT_ENV,
    FFmpegError,
    FFmpegTimeoutError,
    ffmpeg_timeout,
    has_audio_stream,
    media_arg,
    probe_duration,
    run_ffmpeg,
    timeout_for,
)


@pytest.fixture(autouse=True)
def _no_timeout_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep a VTT_FFMPEG_TIMEOUT set in the developer's shell out of these tests."""
    monkeypatch.delenv(TIMEOUT_ENV, raising=False)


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


class TestFfmpegTimeout:
    def test_unknown_duration_uses_default(self) -> None:
        assert ffmpeg_timeout(None) == DEFAULT_TIMEOUT

    def test_short_input_gets_the_floor(self) -> None:
        assert ffmpeg_timeout(1.0) == 60.0

    def test_scales_with_duration(self) -> None:
        assert ffmpeg_timeout(3600.0) == 3630.0

    def test_env_caps_the_timeout(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(TIMEOUT_ENV, "45")
        assert ffmpeg_timeout(3600.0) == 45.0
        assert ffmpeg_timeout(None) == 45.0
        assert ffmpeg_timeout(1.0) == 45.0

    @pytest.mark.parametrize("value", ["abc", "0", "-5", "nan", "inf"])
    def test_invalid_env_is_rejected(self, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
        monkeypatch.setenv(TIMEOUT_ENV, value)
        with pytest.raises(ValueError, match=TIMEOUT_ENV):
            ffmpeg_timeout(10.0)


def _info(duration: float | None, *, audio: bool = True) -> SimpleNamespace:
    return SimpleNamespace(returncode=0, stdout=b"", stderr=ffmpeg_info(duration, audio=audio))


PROBE_CMD = ["ffmpeg", "-nostdin", "-hide_banner", "-i", "file:in.mp4", "-t", "0", "-f", "null", "-"]


class TestProbe:
    """Probes run ffmpeg itself (no ffprobe: the server image ships only the static ffmpeg)."""

    def test_probe_duration_argument_list(self) -> None:
        with patch("subprocess.run", return_value=_info(12.5)) as run:
            assert probe_duration(Path("in.mp4")) == 12.5
        assert run.call_args.args[0] == PROBE_CMD
        assert run.call_args.kwargs["timeout"] == PROBE_TIMEOUT

    def test_probe_duration_reads_hours(self) -> None:
        with patch("subprocess.run", return_value=_info(3723.25)):
            assert probe_duration(Path("in.mp4")) == 3723.25

    def test_probe_timeout_respects_env_ceiling(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(TIMEOUT_ENV, "5")
        with patch("subprocess.run", return_value=_info(1.0)) as run:
            probe_duration(Path("in.mp4"))
        assert run.call_args.kwargs["timeout"] == 5.0

    def test_probe_duration_unparseable(self) -> None:
        with patch("subprocess.run", return_value=_info(None)), pytest.raises(FFmpegError, match="duration"):
            probe_duration(Path("in.mp4"))

    def test_probe_timeout_raises(self) -> None:
        with (
            patch("subprocess.run", side_effect=subprocess.TimeoutExpired(PROBE_CMD, PROBE_TIMEOUT)),
            pytest.raises(FFmpegTimeoutError),
        ):
            probe_duration(Path("in.mp4"))

    def test_has_audio_stream(self) -> None:
        with patch("subprocess.run", return_value=_info(3.0)) as run:
            assert has_audio_stream(Path("in.mp4")) is True
        assert run.call_args.args[0] == PROBE_CMD
        assert run.call_args.kwargs["timeout"] == PROBE_TIMEOUT
        # The output section also lists an Audio stream; only the input's streams count.
        with patch("subprocess.run", return_value=_info(3.0, audio=False)):
            assert has_audio_stream(Path("in.mp4")) is False

    def test_timeout_for_scales_with_probed_duration(self) -> None:
        with patch("subprocess.run", return_value=_info(600.0)):
            assert timeout_for(Path("in.mp3")) == 630.0

    def test_timeout_for_falls_back_when_probe_fails(self) -> None:
        with patch("subprocess.run", return_value=SimpleNamespace(returncode=1, stdout=b"", stderr=b"bad")):
            assert timeout_for(Path("in.mp3")) == DEFAULT_TIMEOUT

    def test_timeout_for_does_not_swallow_a_probe_timeout(self) -> None:
        with (
            patch("subprocess.run", side_effect=subprocess.TimeoutExpired(PROBE_CMD, PROBE_TIMEOUT)),
            pytest.raises(FFmpegTimeoutError),
        ):
            timeout_for(Path("in.mp3"))
