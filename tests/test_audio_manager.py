"""Tests for audio_manager module."""

from pathlib import Path

import pytest

from tests.conftest import FakeFFmpeg, is_probe
from vtt_transcribe.audio_manager import AudioFileManager
from vtt_transcribe.ffmpeg import FFmpegError, FFmpegTimeoutError


class TestAudioFileManager:
    """Test AudioFileManager functionality."""

    def test_extract_from_video_new_file(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        """Should extract audio with one bounded ffmpeg argument list when the file doesn't exist."""
        video_path = tmp_path / "video.mp4"
        audio_path = tmp_path / "audio.mp3"
        video_path.touch()

        AudioFileManager.extract_from_video(video_path, audio_path)

        assert audio_path.read_bytes() == b"audio"
        [(cmd, kwargs)] = fake_ffmpeg.ffmpeg_calls
        assert cmd == [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            f"file:{video_path}",
            "-vn",
            "-acodec",
            "libmp3lame",
            f"file:{audio_path}",
        ]
        assert kwargs["timeout"] == 150.0  # 30 s + the probed 120 s

    def test_extract_from_video_timeout_removes_partial_audio(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        video_path = tmp_path / "video.mp4"
        audio_path = tmp_path / "audio.mp3"
        fake_ffmpeg.hang = True

        with pytest.raises(FFmpegTimeoutError):
            AudioFileManager.extract_from_video(video_path, audio_path)
        assert not audio_path.exists()

    def test_extract_from_video_failure_removes_partial_audio(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        video_path = tmp_path / "video.mp4"
        audio_path = tmp_path / "audio.mp3"
        fake_ffmpeg.fail_with = b"moov atom not found"

        with pytest.raises(FFmpegError, match="moov atom not found"):
            AudioFileManager.extract_from_video(video_path, audio_path)
        assert not audio_path.exists()

    def test_get_duration(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        """Should return audio duration from a bounded ffmpeg probe."""
        audio_path = tmp_path / "audio.mp3"
        fake_ffmpeg.duration = 120.5

        assert AudioFileManager.get_duration(audio_path) == 120.5
        [(cmd, kwargs)] = fake_ffmpeg.calls
        assert is_probe(cmd)
        assert cmd[cmd.index("-i") + 1] == f"file:{audio_path}"
        assert kwargs["timeout"] == 30.0

    def test_extract_chunk(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        """Should cut [start, end) into a numbered chunk with a timeout scaled to the chunk length."""
        audio_path = tmp_path / "audio.mp3"

        chunk_path = AudioFileManager.extract_chunk(audio_path, 60.0, 360.0, 1)

        assert chunk_path == tmp_path / "audio_chunk1.mp3"
        assert chunk_path.exists()
        [(cmd, kwargs)] = fake_ffmpeg.ffmpeg_calls
        assert cmd == [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-ss",
            "60.000",
            "-i",
            f"file:{audio_path}",
            "-t",
            "300.000",
            "-acodec",
            "libmp3lame",
            f"file:{chunk_path}",
        ]
        assert kwargs["timeout"] == 330.0
        assert fake_ffmpeg.calls == fake_ffmpeg.ffmpeg_calls  # the chunk length is known: no probe

    def test_extract_chunk_timeout_removes_partial_chunk(self, tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
        audio_path = tmp_path / "audio.mp3"
        fake_ffmpeg.hang = True

        with pytest.raises(FFmpegTimeoutError):
            AudioFileManager.extract_chunk(audio_path, 0.0, 60.0, 0)
        assert not (tmp_path / "audio_chunk0.mp3").exists()

    def test_find_chunks(self, tmp_path: Path) -> None:
        """Should find all chunk files."""
        audio_path = tmp_path / "audio.mp3"
        (tmp_path / "audio_chunk0.mp3").touch()
        (tmp_path / "audio_chunk1.mp3").touch()
        (tmp_path / "audio_chunk2.mp3").touch()

        chunks = AudioFileManager.find_chunks(audio_path)

        assert len(chunks) == 3
        assert all(chunk.suffix == ".mp3" for chunk in chunks)

    def test_cleanup_files(self, tmp_path: Path) -> None:
        """Should delete audio and all chunks."""
        audio_path = tmp_path / "audio.mp3"
        audio_path.touch()
        chunk0 = tmp_path / "audio_chunk0.mp3"
        chunk1 = tmp_path / "audio_chunk1.mp3"
        chunk0.touch()
        chunk1.touch()

        AudioFileManager.cleanup_files(audio_path)

        assert not audio_path.exists()
        assert not chunk0.exists()
        assert not chunk1.exists()

    def test_cleanup_chunks_only(self, tmp_path: Path) -> None:
        """Should delete only chunks, keeping main file."""
        audio_path = tmp_path / "audio.mp3"
        audio_path.touch()
        chunk0 = tmp_path / "audio_chunk0.mp3"
        chunk1 = tmp_path / "audio_chunk1.mp3"
        chunk0.touch()
        chunk1.touch()

        AudioFileManager.cleanup_chunks_only(audio_path)

        assert audio_path.exists()
        assert not chunk0.exists()
        assert not chunk1.exists()


def test_extract_from_video_skips_if_exists_and_not_force(tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
    """Test that extraction is skipped if audio exists and force=False."""
    video_path = tmp_path / "video.mp4"
    audio_path = tmp_path / "audio.mp3"
    video_path.write_text("fake video")
    audio_path.write_text("existing audio")

    AudioFileManager.extract_from_video(video_path, audio_path, force=False)

    # Should not have been overwritten, nor ffmpeg run
    assert audio_path.read_text() == "existing audio"
    assert fake_ffmpeg.calls == []


def test_extract_from_video_no_audio_track(tmp_path: Path, fake_ffmpeg: FakeFFmpeg) -> None:
    """Test extraction when video has no audio track."""
    video_path = tmp_path / "video.mp4"
    audio_path = tmp_path / "audio.mp3"
    video_path.write_text("fake video")
    fake_ffmpeg.has_audio = False

    AudioFileManager.extract_from_video(video_path, audio_path, force=True)

    # Should not create audio file
    assert not audio_path.exists()
    assert fake_ffmpeg.ffmpeg_calls == []
