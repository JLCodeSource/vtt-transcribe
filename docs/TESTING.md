# Testing Guide

## Running Tests

### Tests
```bash
make test              # All tests with coverage
make test-integration  # Integration tests only
```

## Pre-commit Hooks

Pre-commit hooks automatically run:
- `make format` - Auto-format code
- `make lint` - Check code quality

No pre-push hooks are configured. Before pushing, run the full set:
- `make lint` - ruff, mypy and pyright
- `make test` - the test suite with coverage

Warnings are errors: `pyproject.toml` lists `error` first in pytest's `filterwarnings`, so a new warning fails the suite.

### Installing Hooks
```bash
uv run pre-commit install --hook-type pre-commit
```

## Coverage Requirements
- Keep coverage at or above its current level: new code needs tests, and untested code gets characterisation tests before it is changed.

## Test Output
- Coverage reports: `htmlcov/`
