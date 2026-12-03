"""Tests for the backend-independent WAV conversion in diarization_common."""

import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from vtt_transcribe.diarization_common import SpeakerLabeler
from vtt_transcribe.ffmpeg import FFmpegTimeoutError

PROBE = SimpleNamespace(returncode=0, stdout=b"300\n", stderr=b"")


@pytest.fixture(autouse=True)
def _no_timeout_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VTT_FFMPEG_TIMEOUT", raising=False)


class TestConvertToWav:
    def test_bounded_argument_list(self, tmp_path: Path) -> None:
        src, dst = tmp_path / "in.mp3", tmp_path / "out.wav"
        done = SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        with patch("subprocess.run", side_effect=[PROBE, done]) as run:
            SpeakerLabeler()._convert_to_wav(src, dst)
        assert run.call_args.args[0] == [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-i",
            f"file:{src}",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            f"file:{dst}",
        ]
        assert run.call_args.kwargs["timeout"] == 330.0

    def test_timeout_raises_and_removes_partial_output(self, tmp_path: Path) -> None:
        src, dst = tmp_path / "in.mp3", tmp_path / "out.wav"

        def hang(*_a: object, **_k: object) -> None:
            dst.write_bytes(b"partial")
            raise subprocess.TimeoutExpired(["ffmpeg"], 330)

        with patch("subprocess.run", side_effect=[PROBE, hang]), pytest.raises(FFmpegTimeoutError):
            SpeakerLabeler()._convert_to_wav(src, dst)
        assert not dst.exists()

    def test_failure_removes_partial_output(self, tmp_path: Path) -> None:
        src, dst = tmp_path / "in.mp3", tmp_path / "out.wav"

        def fail(*_a: object, **_k: object) -> SimpleNamespace:
            dst.write_bytes(b"partial")
            return SimpleNamespace(returncode=1, stdout=b"", stderr=b"Invalid data")

        with (
            patch("subprocess.run", side_effect=[PROBE, fail]),
            pytest.raises(RuntimeError, match="Failed to convert to WAV: Invalid data"),
        ):
            SpeakerLabeler()._convert_to_wav(src, dst)
        assert not dst.exists()
