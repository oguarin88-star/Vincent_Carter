"""Compatibility layer ensuring repository root and src package are importable."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
_REPO_ROOT_STR = str(_REPO_ROOT)

if _REPO_ROOT_STR not in sys.path:
    sys.path.insert(0, _REPO_ROOT_STR)

# Ensure standard src.* imports resolve directly to src/ package on disk.
