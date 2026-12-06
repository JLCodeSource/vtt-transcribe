# Contributing to vtt-transcribe

Thank you for your interest in contributing to vtt-transcribe! This document provides guidelines and instructions for development.

## Development Setup

### Prerequisites

- Python 3.11 or newer (3.13 for the diarization extras, which need torch wheels)
- ffmpeg installed on your system
- Git

### Recommended: Using Dev Container

The easiest way to get started is using the provided dev container:

1. Install Docker and VS Code with the "Dev Containers" extension
2. Open the project in VS Code
3. Click "Reopen in Container" when prompted
4. The container includes ffmpeg, GPU support, and all dependencies pre-configured

### Manual Setup

If not using the dev container:

1. **Install ffmpeg:**
   - Ubuntu/Debian: `sudo apt-get install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Windows: Download from https://ffmpeg.org/download.html

2. **Install dependencies:**
   ```bash
   # Basic installation (transcription only)
   make install
   
   # OR: With diarization support (recommended for development)
   make install-diarization
   ```

3. **Setup environment variables:**
   Create a `.env` file in the project root:
   ```bash
   OPENAI_API_KEY="your-openai-api-key"
   HF_TOKEN="your-huggingface-token"  # Only for the pyannote diarization backend
   ```

   Publishing credentials (`TWINE_USERNAME`, `TESTPYPI_API_TOKEN`, `PYPI_API_TOKEN`) are needed only by maintainers; see
   [Building and Publishing](#building-and-publishing).

4. **Install pre-commit hooks:**
   ```bash
   uv run pre-commit install
   ```

### GPU Support for Diarization

Speaker diarization can leverage CUDA GPUs for 10-100x speedup over CPU processing.

**PyTorch and CUDA:**
- The `[diarization]` extra pins `torch==2.15.0`; which build you get (CPU or CUDA) depends on the index you install from
- PyTorch detects CUDA availability at runtime and falls back to CPU
- The sherpa backend (`[sherpa]` extra) is CPU only and needs no torch

**To verify GPU support:**
```bash
# Check if CUDA is available
uv run python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"

# Check CUDA version
uv run python -c "import torch; print(f'CUDA version: {torch.version.cuda}')"
```

**Dev Container GPU Support:**
- The `.devcontainer` is configured for GPU passthrough
- Requires NVIDIA GPU + drivers on host
- Requires `nvidia-container-toolkit` on host
- GPU is automatically used when available

**Manual GPU Setup:**
- Ensure NVIDIA GPU drivers are installed
- For Docker/containers: Install `nvidia-container-toolkit`
- The application uses `--device auto` by default (auto-detects CUDA)
- Override with `--device cuda` or `--device cpu` if needed

## Development Workflow

### Running Tests

```bash
# Run all tests
make test

# Run only integration tests
make test-integration

# Run tests with coverage
uv run pytest --cov=vtt_transcribe --cov-report=html
```

### Code Quality

`ruff` handles linting and formatting; `mypy` and `pyright` check types:

```bash
# Format code
make format

# Check linting and types (ruff, mypy, pyright)
make lint

# Or run individually:
make ruff-check
make mypy
```

**Important:** Always run `make format` and `make lint` before committing.

### Pre-commit Hooks

The project uses pre-commit hooks to ensure code quality:

- `make format` - Auto-formats code with ruff
- `make lint` - Runs ruff check, mypy and pyright

These run automatically on `git commit`. To bypass (not recommended): `git commit --no-verify`

### Test-Driven Development (TDD)

Changes follow test-driven development, one commit per step:

1. **RED:** Write a failing test
   ```bash
   # Run test to confirm it fails
   uv run pytest tests/test_feature.py -v
   # Commit the failing test
   git commit -m "test: add failing test for feature X"
   ```

2. **GREEN:** Implement minimum code to pass
   ```bash
   # Implement feature
   # Run test to confirm it passes
   uv run pytest tests/test_feature.py -v
   # Commit the implementation
   git commit -m "feat: implement feature X"
   ```

3. **REFACTOR:** Improve code quality
   ```bash
   # Refactor code
   # Run tests to ensure nothing broke
   make test
   # Commit refactoring
   git commit -m "refactor: improve feature X implementation"
   ```

Keep the three commits as they are: history is not rewritten, and pull requests land with a regular merge commit.

## Building and Publishing

### Local Build

```bash
# Install build dependencies
make install-build

# Build distribution packages
make build

# Output: dist/vtt_transcribe-{version}-py3-none-any.whl
#         dist/vtt_transcribe-{version}.tar.gz
```

### Testing with TestPyPI

Before publishing to production PyPI, test with TestPyPI:

```bash
# Set TestPyPI credentials in .env (automatically loaded by make targets)
echo 'TWINE_USERNAME="__token__"' >> .env
echo 'TESTPYPI_API_TOKEN="your-testpypi-token"' >> .env

# Source environment to verify
source .env

# Upload to TestPyPI
make publish-test

# Test installation from TestPyPI
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ vtt-transcribe
```

**Note:** The `.env` file will be automatically loaded by Python's `dotenv`, so credentials are available to `twine` without manual export.

### Production Publishing

Production releases are automated via GitHub Actions:

1. **Update version** in `pyproject.toml`
2. **Update CHANGELOG.md** with release notes
3. **Commit and push changes**
   ```bash
   git add pyproject.toml docs/CHANGELOG.md
   git commit -m "chore: bump version to vX.Y.Z"
   git push
   ```

4. **Create and push tag:**
   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

5. **Create GitHub Release:**
   - Go to GitHub repository → Releases → "Draft a new release"
   - Select the tag you just created
   - Add release notes (copy from CHANGELOG.md)
   - Publish release

6. **Automated workflow:**
   - GitHub Actions automatically builds and publishes to PyPI
   - Monitor workflow at: Actions tab → "Publish to PyPI"

### GitHub Actions Workflows

- **CI (`ci.yml`):** Runs on every push/PR to main
  - Installs dependencies
  - Runs linting (`make lint`)
  - Runs tests (`make test`) on Python 3.11
  - Runs dependency, static-security and secret scans

- **Publish (`publish.yml`):** Runs on GitHub release creation
  - Builds package with Hatch
  - Publishes to PyPI using trusted publishing (OIDC)

- **Publish TestPyPI (`publish-testpypi.yml`):** Runs on version tags
  - Publishes to TestPyPI for pre-release validation

- **Release (`release.yml`):** Runs on version tags
  - Creates GitHub releases from tags

- **Nox (`nox-main.yml`):** Runs on pushes to main
  - Lint and tests across Python 3.11-3.14

- **Docker Publish (`docker-publish.yml`):** Runs on releases
  - Builds and publishes base, diarization, and GPU images
  - Updates Docker Hub description from `docs/DOCKER_HUB.md`

- **Docker Edge (`docker-edge.yml`):** Runs on pushes to main
  - Builds the `edge` and `edge-local` images

- **Docker Build Tests:** Validates Dockerfiles
  - `docker-build-test.yml` — Base image (on push/PR to main)
  - `docker-build-test-diarization.yml` — Diarization image (manual trigger)
  - `docker-build-test-diarization-gpu.yml` — GPU image (manual trigger)

## Project Structure

```
vtt-transcribe/
├── vtt_transcribe/              # Main package
│   ├── __init__.py
│   ├── __main__.py              # python -m vtt_transcribe support
│   ├── main.py                  # CLI entry point and stdin handling
│   ├── cli.py                   # CLI argument parsing
│   ├── handlers.py              # Command handlers for transcription workflows
│   ├── transcriber.py           # Whisper API interaction
│   ├── local_whisper.py         # Local faster-whisper engine
│   ├── translator.py            # OpenAI translation
│   ├── local_translate.py       # Local translation (M2M100)
│   ├── ffmpeg.py                # Bounded ffmpeg calls (timeouts, typed errors)
│   ├── audio_manager.py         # Audio extraction and management
│   ├── audio_chunker.py         # Audio chunking for large files
│   ├── diarization.py           # Speaker diarization using pyannote
│   ├── sherpa_diarization.py    # Speaker diarization using sherpa-onnx
│   ├── speakers.py              # Speaker rename, merge, split and export
│   ├── transcript_formatter.py  # Transcript formatting and speaker labeling
│   └── dependencies.py          # Runtime dependency checks (ffmpeg)
├── tests/                       # Test suite
│   ├── test_main.py
│   ├── test_cli.py
│   ├── test_handlers.py
│   ├── test_transcriber.py
│   ├── test_audio_manager.py
│   ├── test_audio_chunker.py
│   ├── test_diarization.py
│   ├── test_ffmpeg.py
│   ├── test_transcript_formatter.py
│   ├── test_stdin_mode.py
│   └── smoke/                   # BATS smoke tests for Docker
├── .github/workflows/           # GitHub Actions (CI, publish, Docker)
├── .devcontainer/               # Dev container configuration
├── docs/                        # Documentation
│   ├── CHANGELOG.md
│   ├── CONTRIBUTING.md          # This file
│   ├── ROADMAP.md
│   ├── RELEASE_CHECKLIST.md
│   ├── DOCKER_HUB.md            # Docker Hub description (auto-synced)
│   └── ...                      # Docker, logging, testing and publishing guides
├── pyproject.toml               # Package metadata and dependencies
├── Dockerfile                   # Base image (CLI + CPU transcription)
├── Dockerfile.diarization       # Diarization CPU image
├── Dockerfile.diarization-gpu   # Diarization GPU image (CUDA)
├── Makefile                     # Development commands
├── noxfile.py                   # Nox multi-version testing
└── ruff.toml                   # Ruff linter configuration
```

## Making Changes

### Branch Naming

- Feature branches: `feature/description`
- Bug fixes: `fix/description`
- Documentation: `docs/description`

### Commit Message Format

We use conventional commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Adding/updating tests
- `refactor`: Code refactoring
- `chore`: Maintenance tasks
- `ci`: CI/CD changes

Keep the subject imperative, at most about 72 characters, with no trailing full stop.

**Examples:**
```
feat(diarization): add ffmpeg validation check
fix(cli): handle missing environment variables gracefully
docs(readme): update installation instructions
test(formatter): add tests for timestamp conversion
```

### Pull Request Process

1. Create a branch from `main`
2. Make your changes following TDD workflow
3. Ensure all tests pass: `make test`
4. Ensure linting passes: `make lint`
5. Update documentation if needed
6. Push your branch and open a Pull Request against `main`
7. Wait for CI checks to pass
8. Address review feedback
9. Once approved, a maintainer merges it with a regular merge commit (no squash, no rebase)

## Code Style

- Follow PEP 8 (enforced by ruff)
- Use type hints (checked by mypy)
- Write docstrings for public functions/classes
- Keep functions focused and testable
- Prefer explicit over implicit
- Write tests for new features

## Getting Help

- **Issues:** Check existing issues or create a new one
- **Documentation:** See README.md and code docstrings

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.
