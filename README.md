# vtt-transcribe

Takes a video or audio file, extracts or splits the audio, and transcribes it to text with
OpenAI's Whisper model (via the `openai` Python client) or, with no API key, with a local
faster-whisper model.

This repository provides a small CLI tool (`vtt`) and a set of helper
functions for handling audio extraction, chunking large audio files, and
formatting verbose JSON transcripts into readable timestamped output.

## Status

**Maintenance mode.** Security fixes only; no new features are planned. Issues and pull requests are welcome but may be answered slowly.

- Latest release: [v0.7.0](https://github.com/JLCodeSource/vtt-transcribe/releases/tag/v0.7.0) (PyPI and Docker).

How the three vtt repos build, publish and deploy, with diagrams: [ARCHITECTURE.md](https://github.com/JLCodeSource/vtt-transcribe-server/blob/main/docs/ARCHITECTURE.md) in vtt-transcribe-server.

## Features
 - Extract audio from video files (writes `.mp3` by default) or transcribe audio directly (.mp3, .wav, .ogg, .m4a)
 - Automatic language detection using Whisper API
 - Manual language override via `--language` flag for improved transcription accuracy
 - Translation support: translate transcripts to any language using `--translate-to`
 - Prefer minute-aligned chunk durations for large audio files exceeding 25MB API limit
 - Transcribe audio via OpenAI's Whisper API with `verbose_json` response format
 - Or transcribe fully locally with `--engine local` (faster-whisper, CPU or GPU, no API key; `pip install vtt-transcribe[local]`)
 - Speaker diarization to identify and label speakers: a light CPU backend (sherpa-onnx, default, no token) or pyannote.audio
 - Format transcripts into human-friendly lines: `[HH:MM:SS - HH:MM:SS] text` with optional speaker labels
 - Shift chunk-local timestamps into absolute timeline when chunking
 - Keep or delete intermediate audio/chunk files based on flags
 - Interactive speaker review to rename/merge speakers after diarization

## Dependencies
 - Python 3.11+

 Compatibility:
 - Core package supports Python 3.11 through 3.14 (tests run on 3.11–3.14).
 - Speaker diarization extras require specific native wheels (torch==2.15.0) and pyannote packages that currently provide prebuilt wheels up to Python 3.13. Therefore, diarization is officially supported up to Python 3.13.
 - If you run on Python 3.14 and need diarization, you may need to build torch from source or use a compatible wheel; this is not recommended for general users.

 - **ffmpeg** (required for video/audio processing; must be on PATH)
 - openai (Whisper API client)
 - faster-whisper (local Whisper engine, optional - requires the [local] extra)
 - sherpa-onnx (default speaker diarization backend, optional - requires the [sherpa] extra)
 - pyannote.audio + torch (alternative diarization backend, optional - requires the [diarization] extra)
 - Dev / test: pytest, mypy, ruff, pre-commit, coverage, python-dotenv

## Prerequisites
 - **ffmpeg must be installed** on your system for video/audio processing
 - **Recommended approach**: Use the provided `.devcontainer` which includes:
   - Pre-configured ffmpeg installation
   - GPU support for diarization (if host has NVIDIA GPU + drivers)
   - All Python dependencies
   - VS Code extensions and settings
 - **Manual setup**: If not using devcontainer, ensure ffmpeg is installed:
   - Ubuntu/Debian: `sudo apt-get install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Windows: Download from https://ffmpeg.org/download.html
 - Every ffmpeg call is bounded: it runs as an argument list (never through a shell) and is killed if it overruns a
   timeout scaled to the input's duration (10 minutes when the duration is unknown). Set `VTT_FFMPEG_TIMEOUT` to a
   positive number of seconds to lower that ceiling for every call. A call that overruns raises `FFmpegTimeoutError`
   (a subclass of `FFmpegError`, in `vtt_transcribe.ffmpeg`), and any partial output file is removed.

## Speaker Diarization
 - The speaker diarization feature (`--diarize`) identifies and labels different speakers in audio
 - **Two backends** (`--diarizer auto|sherpa|pyannote`, default `auto` = sherpa if installed, else pyannote):
   - **sherpa** (default): sherpa-onnx with the pyannote-segmentation-3.0 and NVIDIA TitaNet-small ONNX models. CPU only, **no Hugging Face token, no torch**, about 15x faster than real time on a laptop CPU. Install with `pip install vtt-transcribe[sherpa]`. The two models (about 46 MB) download once from the sherpa-onnx GitHub releases, are verified against pinned SHA-256 hashes and cached in `~/.cache/vtt-transcribe/models` (override with `VTT_MODEL_DIR`). Use `--num-speakers N` when you know the count. Measured on eight synthetic 3-minute LibriSpeech conversations (2-6 speakers, clean speech, no overlap): 12.7% diarization error rate. Overlapping speech is handled less well than by pyannote.
   - **pyannote**: pyannote.audio 4.x on torch (`pip install vtt-transcribe[diarization]`, which also includes sherpa). Better with overlapping speech; supports GPU. Requirements below apply to this backend only.
 - **Requirements (pyannote backend only):**
   - Hugging Face token (set `HF_TOKEN` environment variable or use `--hf-token` flag)
   - **Accept pyannote model terms**: Before using diarization, you must accept the terms for the following models on Hugging Face:
      - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1) ⭐ **Required** - main diarization model
      - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0) ⭐ **Required** - speaker segmentation
      - [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) ⭐ **Required** - community model
      - [pyannote/wespeaker-voxceleb-resnet34-LM](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM) - speaker embedding (auto-downloaded)
      - **How to accept terms**: Visit each ⭐ marked model page while logged into Hugging Face and click "Accept" on the terms
      - Without accepting terms, you'll get authentication errors when attempting diarization
   - Minimum audio duration: ~10 seconds (shorter files may fail)
 - **GPU Support (Optional):**
   - Can leverage CUDA GPUs for faster processing (10-100x speedup)
   - By default, uses `--device auto` which automatically detects and uses CUDA if available
   - To explicitly control device selection, use `--device cuda` or `--device cpu`
   - .devcontainer handles prerequisites for GPU support
   - Prerequisites for GPU support:
     - NVIDIA GPU with CUDA support
     - NVIDIA drivers installed on the host system
     - `nvidia-container-toolkit` installed on the host (for Docker/devcontainer)
   - If GPU is not available or fails, automatically falls back to CPU



## Installation

### From PyPI (Recommended)

```bash
# Basic installation (transcription only)
pip install vtt-transcribe

# OR: With diarization support
pip install vtt-transcribe[diarization]

# Using uv (faster)
uv pip install vtt-transcribe
uv pip install vtt-transcribe[diarization]
```

> **Note:** `pip install vtt-transcribe[sherpa]` is the light option (sherpa-onnx + numpy, about 50 MB of models on first use). Installing with `[diarization]` extras adds large dependencies such as PyTorch and `pyannote.audio`, which significantly increases the download and install size of your environment. The actual diarization model weights are typically downloaded at runtime (e.g., via the Hugging Face cache) on first use, so overall disk usage for diarization (dependencies + cached models) can reach several GB. Only install these extras if you need speaker identification features.

### Using Docker (Alternative)

Docker images are available on Docker Hub and GitHub Container Registry in three variants:

| Image | Tag | Size | Arch | Description |
|-------|-----|------|------|-------------|
| **Base** | `latest` | ~150 MB | amd64, arm64 | Transcription only, lightweight |
| **Diarization** | `diarization` | ~700 MB | amd64 only | Speaker diarization, PyTorch CPU, torchcodec 0.13 |
| **Diarization GPU** | `diarization-gpu` | ~6.5 GB | amd64 only | GPU-accelerated diarization, CUDA 13.2 |

> **Compatibility note:** Diarization images pin `torch==2.15.0` with `torchcodec==0.13.0` per the [torchcodec compatibility table](https://github.com/pytorch/torchcodec#installing-torchcodec). The CPU image uses the PyTorch CPU index to keep the image small (~700 MB vs ~4 GB with bundled CUDA).

```bash
# Pull from Docker Hub (base image)
docker pull jlcodesource/vtt-transcribe:latest

# Pull diarization image (CPU-only, amd64 only, ~700 MB)
docker pull jlcodesource/vtt-transcribe:diarization

# Pull diarization GPU image (CUDA 13.2, amd64 only, ~6.5 GB)
docker pull jlcodesource/vtt-transcribe:diarization-gpu

# OR: Pull from GitHub Container Registry
docker pull ghcr.io/jlcodesource/vtt-transcribe:latest
docker pull ghcr.io/jlcodesource/vtt-transcribe:diarization
docker pull ghcr.io/jlcodesource/vtt-transcribe:diarization-gpu

# Use stdin mode to pipe audio/video data (recommended for Docker)
# Supports video formats (MP4, AVI, WebM) and audio formats (MP3, WAV, OGG)
cat input.mp4 | docker run -i -e OPENAI_API_KEY="your-key" jlcodesource/vtt-transcribe:latest

# Or redirect to save transcript to file
cat input.mp4 | docker run -i -e OPENAI_API_KEY="your-key" jlcodesource/vtt-transcribe:latest > transcript.txt

# With diarization (use the diarization image; HF_TOKEN is needed only for `--diarizer pyannote`)
# Note: Interactive review (--no-review-speakers) automatically disabled in stdin mode
cat input.mp4 | docker run -i -e OPENAI_API_KEY="your-key" -e HF_TOKEN="your-hf-token" jlcodesource/vtt-transcribe:diarization --diarize

# GPU support for diarization (requires the NVIDIA container toolkit + :diarization-gpu image)
cat input.mp4 | docker run -i --gpus all -e OPENAI_API_KEY="your-key" -e HF_TOKEN="your-hf-token" jlcodesource/vtt-transcribe:diarization-gpu --diarize --device cuda
```

**Docker Stdin Mode Limitations:**
- Volume mounting (`-v`) is not supported — use stdin/stdout instead
- Interactive speaker review (`--review-speakers`) is unavailable in stdin mode (auto-disabled)
- For diarization workflows, speaker labels will be generic (SPEAKER_00, SPEAKER_01, etc.)
- Cannot use `-s/--save-transcript`, `-o/--output-audio`, `--apply-diarization`, or `--scan-chunks` flags

**Docker Image Tags:**
- `latest` — Latest stable release (base, transcription-only)
- `diarization` — Latest release with diarization support (CPU-only, amd64 only)
- `diarization-gpu` — Latest release with diarization + CUDA GPU support (amd64 only)
- `0.7.0` — Specific version tags (PEP 440 format), also `0.7.0-diarization` and `0.7.0-diarization-gpu`

For more Docker usage patterns and troubleshooting, see [Docker Registry Documentation](docs/DOCKER_REGISTRY.md).

## Server edition

vtt-transcribe is the transcription package and CLI. A hosted/server edition with a web interface is developed separately in `vtt-transcribe-server`.

## Development Quick Start

This section is for contributors and developers who want to build and run the project from source.

### Option 1: Using devcontainer (Recommended)
1. Open project in VS Code
2. Install "Dev Containers" extension
3. Click "Reopen in Container" when prompted (or use Command Palette: "Dev Containers: Reopen in Container")
4. The devcontainer includes ffmpeg, GPU support, and all dependencies pre-configured

### Option 2: Manual setup

1. Ensure ffmpeg is installed on your system (see Prerequisites above)

2. Run the installer which installs `uv` and creates the project's virtual environment:

```bash
# Basic install (transcription only, no diarization)
make install

# OR: Install with diarization support (includes sherpa-onnx, torch and pyannote.audio)
make install-diarization
```

3. Set up environment variables (see [Setup Environment Variables](#setup-environment-variables) below)

4. Run tests to verify your setup:

```bash
make test
```

## Local transcription (no OpenAI key)

`vtt audio.mp3` uses the OpenAI Whisper API by default. To transcribe on your own machine instead:

```bash
pip install "vtt-transcribe[local,sherpa]"
vtt audio.mp3 --engine local --diarize      # no OPENAI_API_KEY, no HF token
vtt audio.mp3 --engine local --model base --device cpu
```

 - `--engine {openai,local,auto}`: default `openai` (unchanged). `auto` uses the local engine when faster-whisper is installed and no API key is set.
 - `--model`: `tiny`, `base`, `small` (default), `medium`, `large-v3`, `large-v3-turbo`, or a path to a CTranslate2 model.
 - `--device {auto,cuda,gpu,cpu}`: `auto` uses an NVIDIA GPU when CTranslate2 can see one (needs the CUDA 12 cuBLAS and cuDNN 9 libraries, e.g. `pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"`), otherwise the CPU. Quantisation is int8 on the CPU and int8_float16 on the GPU.
 - Models download once from the public `Systran/faster-whisper-*` Hugging Face repositories (no token) into `~/.cache/vtt-transcribe/models/whisper` (`VTT_MODEL_DIR` overrides the base directory).
 - Docker: the images include the local engine; e.g. `docker run -t -v vtt-models:/models -e VTT_MODEL_DIR=/models -v "$PWD:/workspace" jlcodesource/vtt-transcribe audio.mp3 --engine local --diarize` (use `-t`, otherwise the CLI reads stdin). GPU: `--device auto` falls back to the CPU when the CUDA 12 libraries are missing.
 - Output has the same `[HH:MM:SS - HH:MM:SS] text` lines, so `--diarize`, `--language` and `--translate` (Whisper speech-to-English) work as before.
 - `--translate-to LANG` also runs locally with `--engine local`: Meta's MIT-licensed M2M100 418M (CTranslate2 int8, about 490 MB, about 100 languages, any pair), downloaded once from a pinned revision of a public Hugging Face repository into `~/.cache/vtt-transcribe/models/translate`. Timestamps and speaker labels are kept and each line is translated on its own, so quality is below the OpenAI engine on context-dependent sentences. Speed: 60 transcript lines in about 12 s on 4 CPU threads and 1.6 s on an RTX A1000. Needs `sentencepiece`, which the `local` extra installs. With `--engine openai`, `--translate-to` still needs an API key.
 - Measured on 3 minutes of speech (beam size 1, int8): `small` runs at about 0.08x real time on 4 CPU threads and 0.02x on an RTX A1000 Laptop GPU (440 MB VRAM); `base` about 0.03x on CPU; `tiny` 0.016x. See the 0.6.0 changelog for the full table.

### Progress callbacks (library use)

Long jobs can report progress. Every step accepts an optional `progress_callback(fraction: float, message: str) -> None`
(type `vtt_transcribe.progress.ProgressCallback`); `fraction` is 0.0-1.0 within that step and `message` is short status
text. With no callback nothing changes, and a callback that raises is logged and ignored.

```python
from vtt_transcribe.local_whisper import LocalTranscriber
from vtt_transcribe.local_translate import LocalTextTranslator
from vtt_transcribe.sherpa_diarization import SherpaDiarizer

def on_progress(fraction: float, message: str) -> None:
    print(f"{fraction:6.1%} {message}")

LocalTranscriber(progress_callback=on_progress)    # per segment: position in audio / total duration
SherpaDiarizer(progress_callback=on_progress)      # step level: 0.0 at start, 1.0 at finish
LocalTextTranslator(progress_callback=on_progress)  # step level: 0.0 at start, 1.0 at finish
```

The OpenAI `VideoTranscriber(api_key, progress_callback=...)` reports once per chunk when a file is split. The
attribute `.progress_callback` can also be set on an existing object. Fractions are per step; combine them yourself
for one overall bar.

## Setup Environment Variables

You can set environment variables in your shell or create a `.env` file in your project directory:

**Option 1: Shell environment**
```bash
export OPENAI_API_KEY="your-openai-key"
export HF_TOKEN="your-huggingface-token"  # Only needed for --diarize --diarizer pyannote
```

**Option 2: .env file (automatically loaded)**
```bash
# Create a .env file in your project directory
echo 'OPENAI_API_KEY="your-openai-key"' > .env
echo 'HF_TOKEN="your-huggingface-token"' >> .env
```

The tool will automatically load variables from `.env` if the file exists.

**Other environment variables:**
- `VTT_MODEL_DIR`: base directory for downloaded models (default `~/.cache/vtt-transcribe/models`)
- `VTT_FFMPEG_TIMEOUT`: ceiling in seconds on every ffmpeg call (see [Prerequisites](#prerequisites))
- `DISABLE_GPU=1`: force the CPU

Publishing credentials (`TWINE_USERNAME`, `TESTPYPI_API_TOKEN`, `PYPI_API_TOKEN`) are needed only to publish with
`make publish-test` or `make publish`; see [CONTRIBUTING.md](docs/CONTRIBUTING.md).

## Usage

### Command Line

```bash
# Basic transcription (auto-detects language)
vtt path/to/input.mp4

# Manual language specification
vtt path/to/input.mp4 --language es

# Transcribe and translate
vtt path/to/input.mp4 --translate-to French

# With speaker diarization
vtt path/to/input.mp4 --diarize

# Diarization with translation
vtt path/to/input.mp4 --diarize --translate-to Spanish

# Direct audio transcription
vtt path/to/audio.mp3 --diarize

# Using uv run (if installed from source)
uv run vtt path/to/input.mp4
```

#### Stdin/Stdout Mode

For containerized or pipeline usage, vtt supports stdin/stdout mode with both audio and video files:

```bash
# Pipe audio directly to vtt (outputs transcript to stdout)
cat audio.mp3 | vtt

# Pipe video directly to vtt (supports MP4, AVI, WebM, etc.)
cat video.mp4 | vtt

# With Docker (video support)
cat video.mp4 | docker run -i -e OPENAI_API_KEY="$OPENAI_API_KEY" jlcodesource/vtt-transcribe:latest

# With diarization in Docker (--no-review-speakers auto-enabled)
cat video.mp4 | docker run -i \
  -e OPENAI_API_KEY="$OPENAI_API_KEY" \
  -e HF_TOKEN="$HF_TOKEN" \
  jlcodesource/vtt-transcribe:diarization --diarize

# In a pipeline
cat audio.mp3 | vtt > transcript.txt

# Process and save
cat recording.mp3 | vtt | tee transcript.txt | grep "SPEAKER_00"
```

**Notes:**
- Stdin mode is auto-detected when input is piped (non-TTY)
- Output goes to stdout instead of saving to file
- The `-s/--save-transcript` and `-o/--output-audio` flags are incompatible with stdin mode
- **Diarization automatically enables `--no-review-speakers` in stdin mode** (interactive speaker review requires TTY)

### CLI options

**Input/Output:**
 - `input_file`: positional path to the input video or audio file (.mp4, .mp3, .wav, .ogg, .m4a)
 - `-k, --api-key`: OpenAI API key (or set `OPENAI_API_KEY` env var); not needed with `--engine local`
 - `--engine {openai,local,auto}`: transcription engine (default `openai`); see [Local transcription](#local-transcription-no-openai-key)
 - `--model`: local engine model (default `small`)
 - `-o, --output-audio`: path for extracted audio file (defaults to input name with `.mp3`; not allowed if input is already audio)
 - `-s, --save-transcript`: path to save the transcript (will ensure `.txt` extension)

**Output Formats and Speaker Names:**
 - `--format {txt,srt,vtt}`: output format (default `txt`; a `.srt` or `.vtt` extension on `-s` selects it automatically). SRT cues read `Name: text`, VTT uses `<v Name>` voice tags.
 - `--speaker-name ID=NAME`: name a speaker, e.g. `--speaker-name SPEAKER_00=Alice` (repeatable). Unnamed speakers become `Speaker N`. Use it with `--no-review-speakers` (the interactive review renames speakers in the text instead).
 - Example: `vtt talk.mp3 --engine local --diarize --no-review-speakers --speaker-name SPEAKER_00=Alice -s talk.srt`
 - The same rules are available to other Python code as `vtt_transcribe.speakers` (parse, rename, merge, split, export, `translate_segments`).

**Processing Options:**
 - `-f, --force`: re-extract audio even if it already exists
 - `--delete-audio`: delete audio files after transcription (default: keep them)
 - `--scan-chunks`: when input is a chunk file (e.g., `audio_chunk0.mp3`), detect and process all sibling chunks in order

**Translation Options:**
 - `--language LANG`: manually specify source language code (e.g., 'en', 'es', 'fr') to override automatic detection
 - `--translate`: translate audio to English using OpenAI Whisper translations API
 - `--translate-to LANG`: translate transcript to target language (e.g., 'Spanish', 'French') after transcription

**Diarization Options:**
 - `--diarize`: enable speaker diarization (sherpa backend by default: no token needed; pyannote backend needs `HF_TOKEN` and model access)
 - `--diarizer {auto,sherpa,pyannote}`: diarization backend (default `auto`: sherpa if installed, else pyannote)
 - `--num-speakers N`: number of speakers, if known (sherpa backend)
 - `--hf-token`: Hugging Face token for the pyannote backend (or set `HF_TOKEN` env var)
 - `--device`: device for the local engine and pyannote diarization (`auto`, `cuda`/`gpu`, or `cpu`; default: `auto`)
 - `--diarize-only`: run diarization on existing audio without transcription
 - `--apply-diarization PATH`: apply diarization to an existing transcript file
 - `--no-review-speakers`: skip interactive speaker review (default: review is enabled)

### Makefile targets
 - `make install` — installs `uv` and basic dependencies (transcription only, no diarization)
 - `make install-diarization` — installs `uv` and all dependencies including diarization support
 - `make test` — runs the test suite (`pytest`)
 - `make test-integration` — runs only integration tests
 - `make ruff-check` — runs `ruff check .`
 - `make ruff-fix` — runs `ruff format .` (autoformat where supported)
 - `make mypy` — runs `mypy .` for static typing checks
 - `make pylance` — runs `pyright`, the type checker VS Code's Pylance uses
 - `make lint` — runs `ruff`, `mypy` and `pyright` (alias for `ruff-check mypy pylance`)
 - `make format` — runs the automatic ruff-format step (`ruff format .`)
 - `make clean` — remove compiled python artifacts
 - `make build` — build distribution packages
 - `make publish-test` — publish to TestPyPI (requires `TESTPYPI_API_TOKEN` in environment)
 - `make publish` — publish to PyPI (requires `PYPI_API_TOKEN` in environment)

### Notes on linting and typing
 - `ruff` is configured in `ruff.toml`. The rule `COM812` is disabled to avoid
	 conflicts with formatters. A per-file ignore exists for tests to allow certain
	 private-member accesses used in unit tests.
 - Some tests use light mypy `# type: ignore[...]` annotations to accommodate
	 test doubles and dynamically injected modules.

### Testing
 - Run the full test suite with `make test`. The project includes comprehensive
	 unit tests for audio extraction, chunking, timestamp formatting, and the CLI
	 wiring.
 - Note: The project has only been tested on Linux (and WSL2)

### Continuous Integration
 - The repository includes these GitHub Actions workflows:
   - `.github/workflows/ci.yml` — Lint, tests and a security scan on Python 3.11 (push/PR to `main`)
   - `.github/workflows/nox-main.yml` — Runs the nox sessions on Python 3.11-3.14 (push to `main`)
   - `.github/workflows/publish.yml` — Publishes to PyPI via OIDC on GitHub releases
   - `.github/workflows/publish-testpypi.yml` — Publishes to TestPyPI on version tags
   - `.github/workflows/release.yml` — Creates GitHub releases from version tags
   - `.github/workflows/docker-publish.yml` — Builds and publishes Docker images on releases; updates Docker Hub description
   - `.github/workflows/docker-edge.yml` — Builds the `edge` images from `main`
   - `.github/workflows/docker-build-test.yml` — Validates base Dockerfile on push/PR to `main`
   - `.github/workflows/docker-build-test-diarization.yml` — Validates diarization Dockerfile (manual trigger)
   - `.github/workflows/docker-build-test-diarization-gpu.yml` — Validates GPU diarization Dockerfile (manual trigger)

### Acknowledgements
 - This project was developed with test-driven iterations and linting guidance.
 - Parts of the implementation and assistance during development were produced
	 with help from GitHub Copilot.

### Files of interest

 **Source:**
 - [vtt_transcribe/main.py](vtt_transcribe/main.py) — CLI entry point and stdin handling
 - [vtt_transcribe/cli.py](vtt_transcribe/cli.py) — CLI argument parsing
 - [vtt_transcribe/handlers.py](vtt_transcribe/handlers.py) — Command handlers for transcription workflows
 - [vtt_transcribe/transcriber.py](vtt_transcribe/transcriber.py) — Whisper API interaction
 - [vtt_transcribe/audio_manager.py](vtt_transcribe/audio_manager.py) — Audio extraction and management
 - [vtt_transcribe/audio_chunker.py](vtt_transcribe/audio_chunker.py) — Audio chunking for large files
 - [vtt_transcribe/ffmpeg.py](vtt_transcribe/ffmpeg.py) — Bounded ffmpeg calls (timeouts, typed errors)
 - [vtt_transcribe/local_whisper.py](vtt_transcribe/local_whisper.py) — Local faster-whisper engine
 - [vtt_transcribe/local_translate.py](vtt_transcribe/local_translate.py) — Local translation (M2M100)
 - [vtt_transcribe/diarization.py](vtt_transcribe/diarization.py) — Speaker diarization using pyannote
 - [vtt_transcribe/sherpa_diarization.py](vtt_transcribe/sherpa_diarization.py) — Speaker diarization using sherpa-onnx
 - [vtt_transcribe/speakers.py](vtt_transcribe/speakers.py) — Speaker rename, merge, split and export
 - [vtt_transcribe/transcript_formatter.py](vtt_transcribe/transcript_formatter.py) — Transcript formatting and speaker labeling
 - [vtt_transcribe/dependencies.py](vtt_transcribe/dependencies.py) — Runtime dependency checks (ffmpeg)

 **Tests:**
 - [tests/test_main.py](tests/test_main.py) — Main module and stdin mode tests
 - [tests/test_handlers.py](tests/test_handlers.py) — Handler tests
 - [tests/test_cli.py](tests/test_cli.py) — CLI argument parsing tests
 - [tests/test_transcriber.py](tests/test_transcriber.py) — Transcriber tests
 - [tests/test_audio_manager.py](tests/test_audio_manager.py) — Audio management tests
 - [tests/test_audio_chunker.py](tests/test_audio_chunker.py) — Audio chunking tests
 - [tests/test_diarization.py](tests/test_diarization.py) — Diarization tests
 - [tests/test_transcript_formatter.py](tests/test_transcript_formatter.py) — Transcript formatter tests
 - [tests/test_stdin_mode.py](tests/test_stdin_mode.py) — Stdin/stdout mode tests
 - [tests/smoke/](tests/smoke/) — BATS smoke tests for Docker integration

 **Config & Docs:**
 - [CHANGELOG.md](docs/CHANGELOG.md) — Version history and upgrade instructions
 - [pyproject.toml](pyproject.toml) — Package metadata and dependencies
 - [Makefile](Makefile) — Convenience commands for dev tooling
 - [ruff.toml](ruff.toml) — Ruff linter configuration
 - [noxfile.py](noxfile.py) — Nox multi-version test configuration
 - [Dockerfile](Dockerfile) — Base Docker image
 - [Dockerfile.diarization](Dockerfile.diarization) — CPU diarization Docker image
 - [Dockerfile.diarization-gpu](Dockerfile.diarization-gpu) — GPU diarization Docker image
 - [.pre-commit-config.yaml](.pre-commit-config.yaml) — Pre-commit hooks for formatting/linting

### Contributing
 - Please run `make format` and `make lint` before submitting a PR.
 - Run `make test` to ensure all tests pass locally.
 - See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for detailed development setup and workflow.

## Building and Publishing

The project uses Hatch as the build system. Build artifacts can be created and tested locally:

```bash
# Install build dependencies
make install-build

# Build distribution packages (creates dist/*.whl and dist/*.tar.gz)
make build

# Test publishing to TestPyPI
make publish-test

# Production publish to PyPI (via GitHub Actions on release)
# Tag a release: git tag vX.Y.Z && git push origin vX.Y.Z
# GitHub release is created automatically by .github/workflows/release.yml
```

For complete build and publish workflow documentation, see [CONTRIBUTING.md](docs/CONTRIBUTING.md).

### License
 - See the `LICENSE` file in the repository root.

