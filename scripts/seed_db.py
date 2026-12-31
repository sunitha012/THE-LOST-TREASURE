"""Seed the SQLite question bank from `data/questions/questions_bank.json`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import DATA_DIR, DB_PATH  # noqa: E402
from src.data_access.database import Database  # noqa: E402
from src.data_access.repositories import QuestionRepository  # noqa: E402


def seed_database(db_path: Path | str | None = None) -> int:
    """Upsert all questions from JSON into the target SQLite database."""
    q_file = DATA_DIR / "questions" / "questions_bank.json"
    if not q_file.exists():
        raise FileNotFoundError(f"Question bank missing: {q_file}")

    questions = json.loads(q_file.read_text(encoding="utf-8"))
    db = Database(db_path or DB_PATH)
    try:
        repo = QuestionRepository(db)
        return repo.upsert_many(questions)
    finally:
        db.close()


if __name__ == "__main__":
    count = seed_database()
    print(f"Seeded {count} questions into {DB_PATH}")
