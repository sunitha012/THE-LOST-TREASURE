"""Thread-safe per-request SQLite database lifecycle for Flask.

Flask serves multiple phones/browsers concurrently across threads. Opening one
Database connection per request on Flask's `g` object (and closing it on
teardown) avoids SQLite cross-thread errors while reusing our existing
`Database`, `SaveManager`, and `QuestionRepository` classes untouched.
"""

from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, current_app, g

from src.data_access.database import Database
from src.data_access.save_manager import SaveManager


def _ensure_seeded(db: Database, data_dir: Path) -> None:
    """Seed the web question bank from `data/questions/questions_bank.json` if empty."""
    mgr = SaveManager(db)
    if mgr.questions.count() == 0:
        q_file = data_dir / "questions" / "questions_bank.json"
        if q_file.exists():
            questions = json.loads(q_file.read_text(encoding="utf-8"))
            mgr.questions.upsert_many(questions)


def get_db() -> Database:
    """Return the active request's SQLite Database instance."""
    if "tlt_db" not in g:
        db_path = current_app.config["DB_PATH"]
        data_dir = Path(current_app.config["DATA_DIR"])
        g.tlt_db = Database(db_path)
        _ensure_seeded(g.tlt_db, data_dir)
    return g.tlt_db


def get_save_manager() -> SaveManager:
    """Return a SaveManager bound to the active request's Database."""
    if "tlt_save_mgr" not in g:
        g.tlt_save_mgr = SaveManager(get_db())
    return g.tlt_save_mgr


def close_db(exception: BaseException | None = None) -> None:  # noqa: ARG001
    """Close the request's Database connection cleanly after each response."""
    db: Database | None = g.pop("tlt_db", None)
    g.pop("tlt_save_mgr", None)
    if db is not None:
        db.close()


def init_web_db(app: Flask) -> None:
    """Ensure the web SQLite database exists, is migrated, and is seeded at startup."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        db = get_db()
        _ensure_seeded(db, Path(app.config["DATA_DIR"]))
