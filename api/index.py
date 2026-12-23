"""Vercel Python Serverless Function entrypoint for the FastAPI backend."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("VERCEL", "1")

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app, ensure_initialized  # noqa: E402

# Ensure tables & demo seed exist even if ASGI lifespan is skipped on cold start
ensure_initialized()
