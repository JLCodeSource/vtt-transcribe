# Release Checklist for vtt-transcribe

## Pre-Release Validation

### Code Quality
- [ ] All tests passing: `uv run pytest`
- [ ] Type checking clean: `uv run mypy vtt_transcribe/`
- [ ] Linting clean: `uv run ruff check`
- [ ] Pre-commit hooks passing
- [ ] Test coverage has not dropped
- [ ] Smoke tests passing: `bats tests/smoke/*.bats`

### Documentation
- [ ] README.md updated with correct version
- [ ] CHANGELOG.md updated with release notes
- [ ] Installation instructions verified
- [ ] Usage examples tested
- [ ] API documentation current

### Package Configuration
- [ ] pyproject.toml version bumped (update `version` field to the new release version)
- [ ] Package name correct: `vtt-transcribe`
- [ ] Entry points configured: `vtt`
- [ ] Dependencies up to date
- [ ] Python version requirement verified (>=3.11)

### Build & Test
- [ ] Local build successful: `uv run python -m build`
- [ ] Package structure verified
- [ ] Wheel and sdist created
- [ ] Local install test: `pip install dist/*.whl`
- [ ] CLI works after install: `vtt --help`

## PyPI Configuration

### Environments
- [ ] GitHub environment "pypi" configured with protection rules
- [ ] OIDC Trusted Publisher configured for PyPI
- [ ] TestPyPI environment for testing (used for dry-run validation after merge to main)

### Workflow
- [ ] `.github/workflows/publish.yml` configured
- [ ] OIDC permissions set correctly
- [ ] Workflow tested with `workflow_dispatch` (dry-run)

## Release Process

### 1. Create Tag
```bash
git tag vX.Y.Z
git tag -n  # Verify tag
```

### 2. Push Tag
```bash
git push origin vX.Y.Z
```

### 3. Wait for Automated GitHub Release
Pushing the tag triggers `.github/workflows/release.yml` which automatically:
1. Creates a GitHub release with the tag message as the body
2. Adds Docker image information to the release notes
3. Generates release notes from commits

Monitor the release workflow:
```bash
gh run watch
```

View the created release:
```bash
gh release view vX.Y.Z
```

### 4. Monitor GitHub Actions
1. Go to https://github.com/JLCodeSource/vtt-transcribe/actions
2. Watch "Publish to PyPI" workflow
3. Verify all steps complete successfully
4. Check for any errors in logs

### 5. Verify PyPI Publication
- [ ] Package visible at: https://pypi.org/project/vtt-transcribe/
- [ ] New version listed
- [ ] Metadata correct (description, classifiers, URLs)
- [ ] README rendering properly

## Post-Release Validation

### Installation Testing
- [ ] Test pip install: `pip install vtt-transcribe`
- [ ] Test uv run: `uv run vtt --help`
- [ ] Verify CLI works: `vtt --version`
- [ ] Test in fresh virtual environment
- [ ] Test import: `python -c "import vtt_transcribe"`

### Functionality Testing
- [ ] Run sample transcription
- [ ] Verify output format
- [ ] Check error handling
- [ ] Test main features work

### Docker Image Verification
- [ ] Verify Docker images published to Docker Hub: https://hub.docker.com/r/jlcodesource/vtt-transcribe
- [ ] Verify Docker images published to GHCR: https://github.com/JLCodeSource/vtt-transcribe/pkgs/container/vtt-transcribe
- [ ] Verify both base and diarization images available
- [ ] Test Docker image: `docker run --rm jlcodesource/vtt-transcribe:latest --help`

### Documentation Verification
- [ ] PyPI page looks correct
- [ ] Links work (homepage, repository, issues)
- [ ] README displays properly
- [ ] Classifiers appropriate

## Cleanup & Next Steps

### Branch Management
- [ ] Commit all changes
- [ ] Push release branch
- [ ] Create PR to main
- [ ] Review and merge PR
- [ ] Tag release from main
- [ ] Delete release branch

### Documentation
- [ ] README install instructions and latest-release line are current

## Rollback Plan

If something goes wrong:

1. **Before Publishing**: Simply don't create the GitHub release
2. **After Publishing**: 
   - Cannot delete PyPI releases
   - Publish a patch version with the fix
   - Mark problematic version as "yanked" on PyPI if critical

## Notes

- Package name: `vtt-transcribe`
- Import name: `vtt_transcribe`
- CLI command: `vtt`
- Python requirement: >=3.11 (3.11-3.14 supported; diarization with pyannote needs 3.13 or older)
- OIDC publishing (no API tokens needed); one-time setup is in [USER_SETUP_GUIDE.md](USER_SETUP_GUIDE.md)

### Smoke Tests
- Run `bats tests/smoke/standard.bats` and ensure all tests pass.
- Run `bats tests/smoke/stdin.bats` and ensure all tests pass.

### Nox Tests
- Run `nox` to execute all defined sessions and ensure they pass.

