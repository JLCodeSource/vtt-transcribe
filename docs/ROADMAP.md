# Roadmap

vtt-transcribe is in maintenance mode: security fixes only, no new features planned. See [CHANGELOG.md](CHANGELOG.md)
for what each release contains.

## What the package covers

- Transcription with the OpenAI Whisper API or a local faster-whisper model (`--engine local`), for video and audio
  inputs, with chunking for large files.
- Translation with OpenAI (`--translate`, `--translate-to`) or locally (M2M100, `--engine local --translate-to`).
- Speaker diarization with sherpa-onnx (default, no token) or pyannote.audio, with speaker renaming and `txt`, `srt`
  and `vtt` output.
- Stdin/stdout mode, PyPI packaging and Docker images (base, diarization CPU, diarization GPU).
- Bounded ffmpeg calls (`VTT_FFMPEG_TIMEOUT`, `FFmpegTimeoutError`).

## Out of scope

The API server, user management and web frontend live in the separate `vtt-transcribe-server` repository. A static,
in-browser app lives in `vtt-transcribe-web`. This package keeps the transcription library and CLI.

## Known limitations

- Diarization with pyannote supports Python up to 3.13, because torch has no prebuilt wheels for 3.14.
- Overlapping speech is handled better by the pyannote backend than by sherpa.
