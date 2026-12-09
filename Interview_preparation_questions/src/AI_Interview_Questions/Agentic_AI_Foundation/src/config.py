"""Load environment configuration for the demos."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from src.logutil import get_logger

log = get_logger("config")

ROOT = Path(__file__).resolve().parents[1]
log.info("[CONFIG] Loading .env from %s", ROOT / ".env")
load_dotenv(ROOT / ".env")


def require_api_key() -> str:
    log.info("[CONFIG] Looking for GOOGLE_API_KEY / GEMINI_API_KEY")
    key = (
        os.getenv("GOOGLE_API_KEY", "").strip()
        or os.getenv("GEMINI_API_KEY", "").strip()
    )
    if not key or key.startswith("your-key"):
        log.error("[CONFIG] API key missing")
        raise SystemExit(
            "Missing GOOGLE_API_KEY.\n"
            "1. Copy .env.example to .env\n"
            "2. Paste your Gemini API key\n"
            "3. Re-run the lesson"
        )
    # LangChain Google package reads GOOGLE_API_KEY
    os.environ["GOOGLE_API_KEY"] = key
    log.info("[CONFIG] API key found (length=%s)", len(key))
    return key


def model_name() -> str:
    name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
    log.info("[CONFIG] Using model: %s", name)
    return name
