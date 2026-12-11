#!/usr/bin/env python3
"""Build entry point for hosts whose root is the repository root.

Render's Root Directory for this service is the repo root, so `pip install -e .`
finds no `pyproject.toml` there and the build fails. This script installs the
backend from its real location and is safe to run from either directory.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "web-app" / "backend"


def main() -> int:
    if not (BACKEND / "pyproject.toml").exists():
        print(f"No pyproject.toml at {BACKEND}", file=sys.stderr)
        return 1
    return subprocess.call([sys.executable, "-m", "pip", "install", "-e", str(BACKEND)])


if __name__ == "__main__":
    sys.exit(main())
