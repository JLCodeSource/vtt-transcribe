# Multi-stage Dockerfile for vtt-transcribe
# Optimized for size and security with non-root user

# Build stage: Install dependencies and build
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS builder

WORKDIR /app

# Install system dependencies required for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency installation
RUN pip install --no-cache-dir uv

# Copy only dependency files first (for better layer caching)
COPY pyproject.toml README.md ./

# Create virtual environment
RUN uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy source code
COPY vtt_transcribe ./vtt_transcribe

# Install the package with the local Whisper engine (faster-whisper, CPU) and the sherpa-onnx diarizer:
# `vtt --engine local --diarize` then works without an OpenAI key or Hugging Face token.
# VTT_EXTRAS overrides the extras (empty = lean, OpenAI-only install, used by the edge image).
ARG VTT_EXTRAS=local,sherpa
RUN if [ -n "$VTT_EXTRAS" ]; then uv pip install ".[${VTT_EXTRAS}]"; else uv pip install .; fi

# Runtime stage: Minimal image with only runtime dependencies
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS base

# Configurable UID for non-root user (default 1000 for typical Linux desktops)
ARG USER_UID=1000

# Install only runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u "$USER_UID" vttuser

# Set PATH for virtual environment (targets will copy venv)
ENV PATH="/opt/venv/bin:$PATH"

# Ensure Python output is unbuffered
ENV PYTHONUNBUFFERED=1

# ============================================================================
# CLI Target (default) - for standalone transcription
# ============================================================================
FROM base AS cli

# Git commit the image was built from (set by the edge workflow; empty for release builds).
# vtt reads VTT_GIT_SHA so `vtt --version` shows it.
ARG GIT_SHA=""
ENV VTT_GIT_SHA=${GIT_SHA}
LABEL org.opencontainers.image.revision=${GIT_SHA}

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Set working directory for user files
WORKDIR /workspace

# Switch to non-root user
USER vttuser

# Set entrypoint (no CMD - let stdin detection or user args determine behavior)
ENTRYPOINT ["vtt"]
