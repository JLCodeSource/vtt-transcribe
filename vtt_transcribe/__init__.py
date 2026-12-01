"""video-to-text (vtt) package."""

import os
from importlib.metadata import PackageNotFoundError, version

from vtt_transcribe._version import with_git_sha

try:
    __version__ = version("vtt-transcribe")
except PackageNotFoundError:
    __version__ = "unknown"

# Edge images set VTT_GIT_SHA at build time so `vtt --version` shows the exact commit.
__version__ = with_git_sha(__version__, os.environ.get("VTT_GIT_SHA"))

__all__ = ["__version__"]
