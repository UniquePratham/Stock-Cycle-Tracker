#!/usr/bin/env python3
"""Start entry point for hosts whose root is the repository root.

Runs the backend from `web-app/backend` so the package and its assets resolve
the same way they do locally.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "web-app" / "backend"


def main() -> int:
    port = os.environ.get("PORT", "10000")
    return subprocess.call(
        [sys.executable, "run_app.py", "--port", port, "--host", "0.0.0.0"],
        cwd=str(BACKEND),
    )


if __name__ == "__main__":
    sys.exit(main())
