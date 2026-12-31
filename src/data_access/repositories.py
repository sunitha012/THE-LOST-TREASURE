"""Repository classes encapsulating SQL queries for each database domain."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from src.data_access.database import Database, utc_now_iso


class PlayerRepository:
    """CRUD operations for player profiles."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def get_or_create(self, name: str) -> int:
        clean_name = name.strip() or "Detective"
        row = self._db.fetch_one("SELECT id FROM players WHERE name = ?", (clean_name,))
        if row is not None:
            return int(row["id"])
        cur = self._db.execute(
            "INSERT INTO players (name, created_at) VALUES (?, ?)",
            (clean_name, utc_now_iso()),
        )
        return int(cur.lastrowid)


class SettingsRepository:
    """Key-value persistence for audio volume, mute, and default question mode."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def set_value(self, key: str, value: Any) -> None:
        self._db.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, json.dumps(value), utc_now_iso()),
        )

    def get_value(self, key: str, default: Any = None) -> Any:
        row = self._db.fetch_one("SELECT value FROM app_settings WHERE key = ?", (key,))
        if row is None:
            return default
        return json.loads(row["value"])


class QuestionRepository:
    """Reads and seeds educational questions stored in SQLite."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def upsert_many(self, questions: list[dict[str, Any]]) -> int:
        rows = [
            (
                q["id"],
                q.get("level_id"),
                q.get("slot_index"),
                q["category"],
                q["format"],
                int(q["difficulty"]),
                1 if q.get("is_story_fixed") else 0,
                q["prompt"],
                json.dumps(q["payload"]),
                q["hint"],
                q["explanation"],
            )
            for q in questions
        ]
        self._db.executemany(
            """
            INSERT INTO questions (
                id, level_id, slot_index, category, format, difficulty,
                is_story_fixed, prompt, payload_json, hint, explanation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                level_id = excluded.level_id,
                slot_index = excluded.slot_index,
                category = excluded.category,
                format = excluded.format,
                difficulty = excluded.difficulty,
                is_story_fixed = excluded.is_story_fixed,
                prompt = excluded.prompt,
                payload_json = excluded.payload_json,
                hint = excluded.hint,
                explanation = excluded.explanation
            """,
            rows,
        )
        return len(rows)

    def count(self) -> int:
        row = self._db.fetch_one("SELECT COUNT(*) AS cnt FROM questions")
        return int(row["cnt"]) if row else 0

    def get_for_level(self, level_id: int) -> list[sqlite3.Row]:
        return self._db.fetch_all(
            "SELECT * FROM questions WHERE level_id = ? ORDER BY slot_index ASC, id ASC",
            (level_id,),
        )

    def get_by_id(self, question_id: str) -> sqlite3.Row | None:
        return self._db.fetch_one("SELECT * FROM questions WHERE id = ?", (question_id,))

    def get_pool_candidates(
        self,
        category: str,
        max_difficulty: int,
        exclude_ids: set[str],
    ) -> list[sqlite3.Row]:
        rows = self._db.fetch_all(
            """
            SELECT * FROM questions
            WHERE level_id IS NULL AND category = ? AND difficulty <= ?
            ORDER BY difficulty ASC, id ASC
            """,
            (category, max_difficulty),
        )
        return [r for r in rows if r["id"] not in exclude_ids]


class SaveRepository:
    """Manages save slots and all per-save progress tables."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def list_slots(self) -> list[sqlite3.Row]:
        return self._db.fetch_all(
            """
            SELECT s.*, p.name AS player_name
            FROM save_slots s
            JOIN players p ON p.id = s.player_id
            ORDER BY s.slot_number ASC
            """
        )

    def get_slot(self, slot_number: int) -> sqlite3.Row | None:
        return self._db.fetch_one(
            """
            SELECT s.*, p.name AS player_name
            FROM save_slots s
            JOIN players p ON p.id = s.player_id
            WHERE s.slot_number = ?
            """,
            (slot_number,),
        )

    def get_latest_slot(self) -> sqlite3.Row | None:
        return self._db.fetch_one(
            """
            SELECT s.*, p.name AS player_name
            FROM save_slots s
            JOIN players p ON p.id = s.player_id
            ORDER BY s.updated_at DESC, s.id DESC
            LIMIT 1
            """
        )

    def create_or_reset_slot(
        self,
        player_id: int,
        slot_number: int,
        label: str,
        mode: str,
    ) -> int:
        now = utc_now_iso()
        with self._db.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM save_slots WHERE slot_number = ?",
                (slot_number,),
            ).fetchone()
            if existing is not None:
                # Cascades delete child rows in all per-save tables cleanly.
                conn.execute("DELETE FROM save_slots WHERE id = ?", (existing["id"],))
            cur = conn.execute(
                """
                INSERT INTO save_slots (
                    player_id, slot_number, label, mode, current_level_id,
                    total_score, streak, best_streak, total_hints_used,
                    total_time_sec, ending_id, updated_at
                )
                VALUES (?, ?, ?, ?, 1, 0, 0, 0, 0, 0, NULL, ?)
                """,
                (player_id, slot_number, label, mode, now),
            )
            save_id = int(cur.lastrowid)
            conn.execute(
                """
                INSERT INTO level_progress (
                    save_id, level_id, status, lock_digits_json, lock_codes_json,
                    digit_attempts_json, hints_used, skips_used, completed_at
                )
                VALUES (?, 1, 'unlocked', '{}', '{}', '{}', 0, 0, NULL)
                """,
                (save_id,),
            )
        return save_id

    def delete_slot(self, slot_number: int) -> None:
        self._db.execute("DELETE FROM save_slots WHERE slot_number = ?", (slot_number,))

    def load_full_state(self, save_id: int) -> dict[str, Any]:
        slot = self._db.fetch_one(
            """
            SELECT s.*, p.name AS player_name
            FROM save_slots s
            JOIN players p ON p.id = s.player_id
            WHERE s.id = ?
            """,
            (save_id,),
        )
        if slot is None:
            raise ValueError(f"Save ID {save_id} not found.")
        return {
            "slot": dict(slot),
            "levels": [
                dict(r)
                for r in self._db.fetch_all(
                    "SELECT * FROM level_progress WHERE save_id = ? ORDER BY level_id ASC",
                    (save_id,),
                )
            ],
            "clues": [
                dict(r)
                for r in self._db.fetch_all(
                    "SELECT * FROM collected_clues WHERE save_id = ? ORDER BY collected_at ASC",
                    (save_id,),
                )
            ],
            "inventory": [
                dict(r)
                for r in self._db.fetch_all(
                    "SELECT * FROM inventory_items WHERE save_id = ? ORDER BY acquired_at ASC",
                    (save_id,),
                )
            ],
            "decisions": {
                r["decision_key"]: r["decision_value"]
                for r in self._db.fetch_all(
                    "SELECT decision_key, decision_value FROM player_decisions WHERE save_id = ?",
                    (save_id,),
                )
            },
            "achievements": [
                r["achievement_id"]
                for r in self._db.fetch_all(
                    "SELECT achievement_id FROM player_achievements WHERE save_id = ?",
                    (save_id,),
                )
            ],
            "attempts": [
                dict(r)
                for r in self._db.fetch_all(
                    "SELECT * FROM question_attempts WHERE save_id = ? ORDER BY id ASC",
                    (save_id,),
                )
            ],
        }

    def save_snapshot(
        self,
        save_id: int,
        *,
        slot_data: dict[str, Any],
        levels: list[dict[str, Any]],
        clues: list[dict[str, Any]],
        inventory: list[dict[str, Any]],
        decisions: list[dict[str, Any]],
        achievements: list[str],
    ) -> None:
        now = utc_now_iso()
        with self._db.transaction() as conn:
            conn.execute(
                """
                UPDATE save_slots
                SET label = ?, mode = ?, current_level_id = ?, total_score = ?,
                    streak = ?, best_streak = ?, total_hints_used = ?,
                    total_time_sec = ?, ending_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    slot_data["label"],
                    slot_data["mode"],
                    int(slot_data["current_level_id"]),
                    int(slot_data["total_score"]),
                    int(slot_data["streak"]),
                    int(slot_data["best_streak"]),
                    int(slot_data["total_hints_used"]),
                    int(slot_data["total_time_sec"]),
                    slot_data.get("ending_id"),
                    now,
                    save_id,
                ),
            )
            for lvl in levels:
                conn.execute(
                    """
                    INSERT INTO level_progress (
                        save_id, level_id, status, lock_digits_json, lock_codes_json,
                        digit_attempts_json, hints_used, skips_used, completed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(save_id, level_id) DO UPDATE SET
                        status = excluded.status,
                        lock_digits_json = excluded.lock_digits_json,
                        lock_codes_json = excluded.lock_codes_json,
                        digit_attempts_json = excluded.digit_attempts_json,
                        hints_used = excluded.hints_used,
                        skips_used = excluded.skips_used,
                        completed_at = excluded.completed_at
                    """,
                    (
                        save_id,
                        int(lvl["level_id"]),
                        lvl["status"],
                        json.dumps(lvl["lock_digits"]),
                        json.dumps(lvl["lock_codes"]),
                        json.dumps(lvl["digit_attempts"]),
                        int(lvl["hints_used"]),
                        int(lvl["skips_used"]),
                        lvl.get("completed_at"),
                    ),
                )
            for clue in clues:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO collected_clues (
                        save_id, clue_id, level_id, title, description, is_critical, collected_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        save_id,
                        clue["clue_id"],
                        int(clue["level_id"]),
                        clue["title"],
                        clue["description"],
                        1 if clue.get("is_critical") else 0,
                        clue.get("collected_at") or now,
                    ),
                )
            for item in inventory:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO inventory_items (
                        save_id, item_id, level_id, name, description, icon_key, acquired_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        save_id,
                        item["item_id"],
                        int(item["level_id"]),
                        item["name"],
                        item["description"],
                        item.get("icon_key", "item_default"),
                        item.get("acquired_at") or now,
                    ),
                )
            for dec in decisions:
                conn.execute(
                    """
                    INSERT INTO player_decisions (
                        save_id, decision_key, decision_value, level_id, decided_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(save_id, decision_key) DO UPDATE SET
                        decision_value = excluded.decision_value,
                        level_id = excluded.level_id,
                        decided_at = excluded.decided_at
                    """,
                    (
                        save_id,
                        dec["decision_key"],
                        str(dec["decision_value"]),
                        int(dec["level_id"]),
                        dec.get("decided_at") or now,
                    ),
                )
            for ach_id in achievements:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO player_achievements (save_id, achievement_id, unlocked_at)
                    VALUES (?, ?, ?)
                    """,
                    (save_id, ach_id, now),
                )

    def record_attempt(
        self,
        save_id: int,
        *,
        question_id: str,
        level_id: int,
        category: str,
        submitted_answer: str,
        is_correct: bool,
        was_skipped: bool,
        hints_used: int,
        time_spent_sec: float,
        points_awarded: int,
    ) -> None:
        self._db.execute(
            """
            INSERT INTO question_attempts (
                save_id, question_id, level_id, category, submitted_answer,
                is_correct, was_skipped, hints_used, time_spent_sec,
                points_awarded, attempted_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                save_id,
                question_id,
                int(level_id),
                category,
                submitted_answer[:500],
                1 if is_correct else 0,
                1 if was_skipped else 0,
                int(hints_used),
                round(float(time_spent_sec), 2),
                int(points_awarded),
                utc_now_iso(),
            ),
        )

    def get_category_stats(self, save_id: int) -> list[sqlite3.Row]:
        return self._db.fetch_all(
            """
            SELECT
                category,
                COUNT(*) AS total,
                SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct,
                SUM(CASE WHEN was_skipped = 1 THEN 1 ELSE 0 END) AS skipped,
                SUM(points_awarded) AS points
            FROM question_attempts
            WHERE save_id = ?
            GROUP BY category
            ORDER BY category ASC
            """,
            (save_id,),
        )

    def get_skipped_questions(self, save_id: int) -> list[sqlite3.Row]:
        return self._db.fetch_all(
            """
            SELECT DISTINCT q.id, q.level_id, q.category, q.prompt, q.explanation
            FROM question_attempts a
            JOIN questions q ON q.id = a.question_id
            WHERE a.save_id = ? AND a.was_skipped = 1
              AND NOT EXISTS (
                  SELECT 1 FROM question_attempts b
                  WHERE b.save_id = a.save_id
                    AND b.question_id = a.question_id
                    AND b.is_correct = 1
              )
            ORDER BY q.level_id ASC, q.id ASC
            """,
            (save_id,),
        )
