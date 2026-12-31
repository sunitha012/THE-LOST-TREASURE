"""Configuration for the Flask web & mobile edition.

Local mode (default):
    Uses a separate `saves_web/` SQLite database so the desktop Pygame
    `saves/the_lost_treasure.db` is never touched or overwritten.

Production / Public mode (`DATABASE_URL` set, `TLT_PUBLIC_MODE=1`):
    Uses PostgreSQL for durable persistent accounts & save slots across
    restarts/redeploys, disables server-side arbitrary Python subprocess
    execution (runs Python puzzles client-side via Pyodide WebAssembly),
    and enforces Secure HTTP-only session cookies over HTTPS.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from config.settings import ASSETS_DIR, BASE_DIR, DATA_DIR

WEB_DIR: Path = Path(__file__).resolve().parent
WEB_SAVES_DIR: Path = BASE_DIR / "saves_web"
WEB_DB_PATH: Path = WEB_SAVES_DIR / "web_treasure.db"

DEFAULT_HOST: str = os.environ.get("TLT_WEB_HOST", "0.0.0.0")
DEFAULT_PORT: int = int(os.environ.get("PORT") or os.environ.get("TLT_WEB_PORT", "5000"))

# Render / Supabase / Neon sometimes supply `postgres://`; psycopg requires `postgresql://`.
_raw_db_url = os.environ.get("DATABASE_URL", "").strip()
if _raw_db_url.startswith("postgres://"):
    _raw_db_url = "postgresql://" + _raw_db_url[len("postgres://") :]

PUBLIC_MODE: bool = os.environ.get("TLT_PUBLIC_MODE", "0") == "1"
DATABASE_URL: str = _raw_db_url

# Production secret key (set TLT_SECRET_KEY in Render Environment).
DEFAULT_SECRET_KEY: str = os.environ.get("TLT_SECRET_KEY") or secrets.token_hex(32)


class WebConfig:
    """Flask configuration defaults."""

    SECRET_KEY: str = DEFAULT_SECRET_KEY
    DB_PATH: Path = WEB_DB_PATH
    DATABASE_URL: str = DATABASE_URL
    PUBLIC_MODE: bool = PUBLIC_MODE
    ASSETS_DIR: Path = ASSETS_DIR
    DATA_DIR: Path = DATA_DIR
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SESSION_COOKIE_SECURE: bool = os.environ.get("TLT_HTTPS", "0") == "1"
    MAX_CONTENT_LENGTH: int = 256 * 1024  # 256 KB max request payload
    TESTING: bool = False
