# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.7.0] - 2026-12-04

### Changed
- moviepy is no longer a dependency, and neither are imageio, imageio-ffmpeg, proglog or decorator, which came with
  it. Core always ran the `ffmpeg` on your PATH, so nothing changes for the CLI; a plain install is smaller. Install
  ffmpeg from your system's package manager if you do not have it (the start-up check says how).

### Fixed
- Every ffmpeg call core makes is bounded: a hung or very slow ffmpeg is stopped and raises
  `vtt_transcribe.ffmpeg.FFmpegTimeoutError` (a `FFmpegError`) instead of blocking for ever. The limit scales with the
  input's duration; `VTT_FFMPEG_TIMEOUT` (seconds) sets an optional ceiling on every call.

### Internal
- pytest treats warnings as errors by default.
- Security scans and an edge CLI image in CI; dependency updates (pyannote-audio 4.1.1, sherpa-onnx 2.0.3,
  openai 3.60.0 and others).

## [0.6.2] - 2026-11-22

### Added
- Optional `progress_callback(fraction: float, message: str)` (`vtt_transcribe.progress.ProgressCallback`) on
  `LocalTranscriber` (per segment: position in audio / total duration), `VideoTranscriber` (OpenAI, per chunk),
  `SherpaDiarizer` / `SpeakerLabeler` and `LocalTextTranslator` (step start 0.0 and finish 1.0). No callback means
  unchanged behaviour; a raising callback is logged and ignored. See the README.

### Fixed
- Local translation (`--engine local --translate-to`) silently dropped sentences: M2M100 translates only part of a
  multi-sentence input (the Spanish line "Buenos días a todos. Hoy vamos a hablar de ..." lost "Buenos días a
  todos"). Each line is now split into sentences, translated in one batch and rejoined; timestamps, speaker labels
  and line structure are unchanged.
- Speaker detection no longer collapses similar voices into one speaker: when the default pass (threshold 0.95)
  finds a single speaker, the audio is re-clustered at 0.90 and that result is kept if the split looks real (the
  smaller speaker has at least 15% of the speech and there are at least 3 turns). The two-person
  `tests/hello_conversation.*` sample now gives 2 speakers (it gave 1). `--num-speakers` is unchanged, and files
  that already have 2+ speakers at 0.95 are untouched.

  Threshold sweep (8 synthetic 3-minute LibriSpeech conversations, 2-6 speakers; mean DER, collar 0.25 s) and the
  speaker count on `hello_conversation`:

  | threshold | mean DER | hello_conversation speakers |
  |-----------|----------|------------------------------|
  | 0.90      | 14.29%   | 2 |
  | 0.91      | 14.29%   | 1 |
  | 0.92      | 14.29%   | 1 |
  | 0.93      | 14.29%   | 1 |
  | 0.94      | 14.13%   | 1 |
  | 0.95      | 12.73%   | 1 |
  | 0.95 + re-cluster at 0.90 when 1 speaker | 12.73% (no benchmark file collapses) | 2 |

  No single threshold gives both, hence the second pass. `hello_voices.mp3` (one 2-second utterance) stays at 1
  speaker and `two-voices.wav` at 2 at every setting; 8 single-speaker 40-95 s clips cut from the benchmark are not
  split at 0.90.

## [0.6.1] - 2026-11-17

### Added
- The Docker images now include the `local` extra (faster-whisper, sentencepiece), and the base image also
  includes `sherpa`: `docker run -t jlcodesource/vtt-transcribe ... --engine local --diarize` works with no
  OpenAI key or Hugging Face token. Mount a volume and set `VTT_MODEL_DIR` to keep downloaded models.

### Fixed
- `--engine local` with `--device auto` on a GPU host without the CUDA 12 libraries (cuBLAS 12, cuDNN 9) crashed
  at the first transcription ("libcublas.so.12 is not found"). It now warns and falls back to the CPU; an explicit
  `--device cuda` still raises. The diarization-gpu image ships CUDA 13 libraries, so it runs the local engine on
  the CPU.

## [0.6.0] - 2026-11-16

### Added
- `--format {txt,srt,vtt}` (also chosen by a `.srt`/`.vtt` extension on `-s`) and repeatable
  `--speaker-name ID=NAME` for named-speaker subtitle export from the CLI, built on `vtt_transcribe.speakers`.
- `vtt_transcribe.speakers`: pure helpers for speaker review shared by the CLI and the server (parse a transcript,
  rename, merge and split speakers, apply names, export as txt/SRT/VTT), plus `translate_segments` (segment-wise
  translation with any text-to-text translator, keeping original and translation per segment).
- **Local Whisper engine.** `--engine {openai,local,auto}` (default `openai`, so existing behaviour is unchanged).
  `local` transcribes with faster-whisper (CTranslate2) on the CPU or an NVIDIA GPU (`--device`), with no
  OpenAI key and, combined with the sherpa diarizer, no Hugging Face token:
  `vtt audio.mp3 --engine local --diarize`. `auto` picks local when installed and no API key is set.
- `--model` (tiny, base, small (default), medium, large-v3, large-v3-turbo, or a local path). Models are cached in
  `~/.cache/vtt-transcribe/models/whisper` (`VTT_MODEL_DIR` overrides the base directory).
- New `local` extra (`pip install vtt-transcribe[local]`). `--translate` (speech to English) also works locally.
- **Local `--translate-to`.** With `--engine local`, text translation uses Meta's MIT-licensed M2M100 418M via
  CTranslate2 int8 (about 490 MB, about 100 languages, any pair; NLLB was rejected for its CC-BY-NC licence). The
  model downloads once from a pinned revision into `~/.cache/vtt-transcribe/models/translate`; timestamps and
  speaker labels are preserved. 60 lines take about 12 s on 4 CPU threads and 1.6 s on an RTX A1000. The `local`
  extra adds `sentencepiece`. With `--engine openai`, `--translate-to` still uses the OpenAI API.
- Benchmark (178 s of speech, beam 1, int8; CPU limited to 4 threads, GPU is an RTX A1000 Laptop 4 GB with
  int8_float16): tiny 0.016x / 0.007x real time (CPU / GPU), base 0.027x / 0.008x, small 0.081x / 0.019x
  (440 MB VRAM), medium 0.046x on GPU (1.1 GB), large-v3-turbo 0.052x on GPU (1.2 GB).

## [0.5.0] - 2026-11-15

### Added
- **sherpa-onnx diarization backend (new default).** `--diarize` now uses sherpa-onnx with the
  pyannote-segmentation-3.0 and NVIDIA TitaNet-small ONNX models: CPU only, no torch, no Hugging Face token,
  no gated model terms. Models (about 46 MB) are downloaded once, verified by SHA-256 and cached in
  `~/.cache/vtt-transcribe/models` (`VTT_MODEL_DIR` overrides). Measured 12.7% diarization error rate on
  eight synthetic 3-minute LibriSpeech conversations (clean speech, no overlap) at about 15x real time.
- `--diarizer {auto,sherpa,pyannote}` (default `auto`: sherpa when installed, otherwise pyannote) and
  `--num-speakers N`.
- New `sherpa` extra (`pip install vtt-transcribe[sherpa]`). The `diarization` extra now also installs
  sherpa-onnx.

### Changed
- The transcript-labelling code and formatting helpers moved to `vtt_transcribe.diarization_common`
  (still re-exported from `vtt_transcribe.diarization`).
- pyannote remains available for overlap-heavy audio and GPU use (`--diarizer pyannote`, needs `HF_TOKEN`).

## [0.4.0] - 2026-11-11

### Changed
- **Server and web interface moved out.** The FastAPI server, user management, OAuth, database layer, Svelte
  frontend and Docker Compose stack now live in a separate, private repository. This package is the
  transcription library and CLI.
- **BREAKING: the `api` extra is removed.** `pip install vtt-transcribe[api]` no longer installs the server.
- **torch 2.15 / CUDA 13.2.** The diarization extra now uses torch 2.15.0, torchaudio 2.11.1 and torchcodec
  0.13.0 (PR #435); the GPU image moved from the CUDA 12.8 to the CUDA 13.2 wheels. pyannote.audio 4.0.7 gives
  identical results on torch 2.15 and 2.8.
- Python 3.11 or newer is required.
- The devcontainer no longer depends on the Compose stack's network.

## [0.3.1] - 2026-02-09

### Fixed
- **Critical: pyannote.audio + torchcodec compatibility** — Upgrade to `pyannote.audio>=4.0.0`
  with `torchcodec>=0.6.0,<0.8` pinned for `torch==2.8.0` ABI compatibility. pyannote 4.x
  uses torchcodec for audio decoding and torchaudio for resampling. The `<0.8` cap on
  torchcodec prevents pulling versions built for torch 2.9+ (0.8 requires torch 2.9, 0.9 requires torch nightly)
- **Add torchaudio dependency** — Add `torchaudio>=2.2.0` to `[diarization]` extra; pyannote.audio
  4.x requires torchaudio for audio resampling
- **Dockerfile updates** — Add `torchcodec>=0.6.0,<0.8` to both diarization Dockerfiles;
  update pyannote.audio constraint to `>=4.0.0`
- **GPU Dockerfile UID conflict** — NVIDIA CUDA base images ship with `ubuntu` user at UID 1000;
  now explicitly evicts conflicting user before creating `vttuser`
- **GPU Docker build disk space** — Added disk cleanup step to free ~20GB of pre-installed
  software (.NET, Android SDK, GHC, JVM) before building the GPU image in CI
- **Improved error reporting** — `check_diarization_dependencies()` now uses `importlib.util.find_spec()`
  instead of bare imports to avoid triggering heavy native library loading (torchcodec C++ extensions)
- **Python 3.14 test isolation** — Added `@pytest.mark.diarization` to 12 tests that exercise
  diarization code paths, so `tests_core` session correctly excludes them on Python 3.14

### Added
- Dependency constraint tests validating pyannote.audio, torchaudio, and torchcodec version requirements
- `nox[pbs]` extra for automatic Python interpreter download in multi-version testing
- `tests_core` added to default nox sessions for Python 3.14 testing
- **First PyPI publication** — `pip install vtt-transcribe` now works

## [0.3.0] - 2026-02-09

### Added
- **Docker support**: Multi-stage Dockerfiles with optimized builds for three image variants
  - Base image: ~150 MB multi-arch (amd64, arm64) — transcription only
  - Diarization CPU image: ~700 MB (amd64 only) — PyTorch CPU with torchcodec 0.7
  - Diarization GPU image: ~6.5 GB (amd64 only) — CUDA 12.8 with torchcodec 0.7
  - Published to Docker Hub (`jlcodesource/vtt-transcribe`) and GitHub Container Registry (GHCR)
  - Automated Docker Hub description updates from `docs/DOCKER_HUB.md`
- **Stdin/stdout support**: Pipe audio/video data through Docker containers
  - Auto-detection of stdin input (non-TTY detection via `sys.stdin.isatty()`)
  - Binary audio data handling with automatic format detection (MP4, AVI, WebM, MP3, WAV, OGG)
  - Transcript output to stdout (no file saving in stdin mode)
  - Speaker review automatically disabled in stdin mode (non-interactive)
  - Validation: incompatible flags rejected (-s, -o, --apply-diarization, --scan-chunks)
  - BATS smoke tests for Docker integration testing
- **Issue tracking**: Migrated from GitHub Issues to beads CLI (`bd`)
- **CI workflows**: 8 GitHub Actions workflows covering CI, publishing, Docker builds, and releases

### Changed
- **Python version support**: Documented support for Python 3.10–3.14; CI currently tests Python 3.10 only
- **Test coverage**: 291 tests passing with 100% coverage on all `vtt_transcribe/` source files
  - Added comprehensive stdin/stdout mode tests
  - Added format detection edge case tests (empty data, unknown ftyp brands)
  - Fixed test isolation with autouse fixtures

### Fixed
- **Trailing newline**: `--save-transcript` output now always ends with a trailing newline
- **Docker torchcodec ABI**: Pinned `torchcodec==0.7.0` for compatibility with `torch==2.8.0`
- **Docker GPU image**: Added `libpython3-dev` to runtime stage; `useradd` fallback for UID conflicts
- **Docker Hub auth**: Upgraded `peter-evans/dockerhub-description` to v5 for PAT scope compatibility
- Documentation consistency across README, RELEASE_CHECKLIST, and CI workflows

## [0.3.0b3] - 2026-02-01

### Changed
- **Package name**: Renamed from `vtt` to `vtt_transcribe` for PyPI publication
  - All imports updated: `from vtt.` → `from vtt_transcribe.`
  - CLI command remains `vtt` for ease of use
- **Build system**: Migrated to Hatch for modern Python packaging
  - Added `hatchling` as build backend
  - Configured package discovery in `pyproject.toml`
  - Added explicit Python version requirement (>=3.13)
- **GitHub Actions**: Configured OIDC publishing workflow for PyPI
  - Added workflow_dispatch trigger for testing
  - Automated publishing on release creation
- **Dependencies**: Added `hatch` and `build` to dev dependencies
- **Testing**: Added comprehensive package structure tests
  - Test CLI entry point
  - Test package imports
  - 207 tests passing with 95% coverage

### Added
- PyPI publication support with Trusted Publishers (OIDC)
- Automated build and publish workflow
- Package structure validation tests

## [0.3.0b0] - 2026-01-31

### Added
- **Speaker diarization support**: Identify and label different speakers in transcripts using pyannote.audio
  - New `--diarize` flag to enable speaker identification
  - Interactive speaker review to rename/merge speakers
  - GPU support for faster processing (10-100x speedup)
  - Device selection via `--device` flag (`auto`, `cuda`, or `cpu`)
  - Requires Hugging Face token and model access
- **Direct audio transcription**: First-class support for audio-only inputs (.mp3, .wav, .ogg, .m4a)
  - Accepts audio files directly without video processing
  - New `--scan-chunks` flag to process all sibling chunk files
- **Enhanced timestamp format**: Changed from MM:SS to HH:MM:SS for better handling of long recordings
- **Modular architecture**: Refactored codebase into separate modules for better maintainability
  - `vtt.main`: CLI entrypoint and transcriber
  - `vtt.cli`: Command-line argument parsing
  - `vtt.handlers`: High-level processing handlers
  - `vtt.audio_manager`: Audio extraction and chunking
  - `vtt.audio_chunker`: Audio chunk management
  - `vtt.transcript_formatter`: Transcript formatting logic
  - `vtt.diarization`: Speaker diarization functionality

### Changed
- **BREAKING**: Diarization dependencies now optional
  - `pyannote.audio` and `torch` moved to optional `[diarization]` extra
  - Users must explicitly install with: `uv sync --extra diarization` or `pip install vtt-transcribe[diarization]`
  - Use `make install-diarization` instead of `make install` to include diarization support
- **Dependency updates**: `python-dotenv` moved from dev dependencies to main dependencies
- Version format corrected to PEP 440 compliant: `0.3.0b0` (was `0.3.0_beta0`)

### Fixed
- Corrected chunk file sorting to handle indices >= 10 correctly (numerical sort instead of lexicographic)
- Fixed CLI help text examples to show correct argument order
- Resolved NameError in GPU memory checking when device is CPU
- Updated stale line number references in comments after refactoring

## Upgrading from 0.2.0

### For users NOT using speaker diarization
If you are only using basic transcription features (no speaker identification), no changes are required. Simply upgrade to 0.3.0b0:

```bash
uv sync
# or
pip install --upgrade vtt-transcribe
```

### For users using or planning to use speaker diarization
If you were using diarization features in a development version OR plan to use the new diarization features in 0.3.0:

**Using uv:**
```bash
uv sync --extra diarization
```

**Using pip:**
```bash
pip install vtt-transcribe[diarization]
```

**Using make:**
```bash
make install-diarization
```

This will install the required dependencies: `pyannote.audio` and `torch`.

### Why this change?
The diarization dependencies (torch + pyannote.audio) are quite large (~2-4GB) and not needed by all users. Making them optional:
- Reduces installation time and disk space for users who only need transcription
- Allows users to choose whether they need GPU support (torch with CUDA)
- Provides flexibility for different deployment scenarios (cloud vs local, CPU vs GPU)

## [0.2.0] - 2026-01-25

Initial stable release with core transcription functionality.

### Features
- Extract audio from video files
- Chunk large audio files to handle 25MB Whisper API limit
- Transcribe audio using OpenAI's Whisper API
- Format transcripts with timestamps
- Command-line interface
