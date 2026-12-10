"""Turnkey launcher for Stock Cycle Tracker."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from stock_cycle_tracker.ui.google_oauth import google_oauth_enabled
from stock_cycle_tracker.ui.server import build_app


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Stock Cycle Tracker.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    parser.add_argument("--db", default="stock_cycle_tracker.db", help="SQLite database path")
    args = parser.parse_args()

    args.port = int(os.environ.get("PORT", args.port))
    args.host = os.environ.get("HOST", args.host)

    has_pg = os.environ.get("DATABASE_URL", "").strip().startswith(("postgres://", "postgresql://"))
    db_display = "PostgreSQL (DATABASE_URL)" if has_pg else f"SQLite ({Path(args.db).resolve()})"

    print("============================================================")
    print("  Stock Cycle Tracker")
    print(f"  Server URL:   http://{args.host}:{args.port}")
    print(f"  Database:     {db_display}")
    print(f"  Google OAuth: {'ENABLED' if google_oauth_enabled() else 'Not configured'}")
    print("============================================================")

    import uvicorn

    app = build_app(db_path=args.db)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
