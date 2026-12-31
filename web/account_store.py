"""Dual-backend Account & Persistent Save Store (PostgreSQL in production, SQLite locally).

When `DATABASE_URL` is configured (Render + Neon / Supabase PostgreSQL), all
player accounts, hashed credentials, settings, and cross-device save slots are
stored durably inside PostgreSQL using parameterized `%s` queries.

When `DATABASE_URL` is empty (local PC / Wi-Fi / pytest), it transparently uses
a local SQLite file under `saves_web/` with identical API and parameterized `?`
queries — zero setup friction and zero changes to the desktop Pygame version.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True)
class AccountInfo:
    """Safe public representation of a player account (never exposes password_hash)."""

    account_id: str
    username: str
    is_guest: bool
    created_at: str


_PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS web_accounts (
    account_id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    is_guest BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS web_saves (
    account_id TEXT NOT NULL REFERENCES web_accounts(account_id) ON DELETE CASCADE,
    slot_number INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 3),
    player_name TEXT NOT NULL,
    label TEXT NOT NULL,
    mode TEXT NOT NULL,
    current_level_id INTEGER NOT NULL DEFAULT 1,
    total_score INTEGER NOT NULL DEFAULT 0,
    state_json TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (account_id, slot_number)
);

CREATE TABLE IF NOT EXISTS web_settings (
    account_id TEXT PRIMARY KEY REFERENCES web_accounts(account_id) ON DELETE CASCADE,
    settings_json TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);
"""

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS web_accounts (
    account_id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    is_guest INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS web_saves (
    account_id TEXT NOT NULL,
    slot_number INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 3),
    player_name TEXT NOT NULL,
    label TEXT NOT NULL,
    mode TEXT NOT NULL,
    current_level_id INTEGER NOT NULL DEFAULT 1,
    total_score INTEGER NOT NULL DEFAULT 0,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (account_id, slot_number),
    FOREIGN KEY (account_id) REFERENCES web_accounts(account_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS web_settings (
    account_id TEXT PRIMARY KEY,
    settings_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES web_accounts(account_id) ON DELETE CASCADE
);
"""


class AccountStore:
    """Manages independent player accounts & persistent cross-device saves."""

    def __init__(self, *, database_url: str = "", sqlite_path: Path | None = None) -> None:
        self._database_url = database_url.strip()
        self._sqlite_path = sqlite_path
        self.backend = "postgresql" if self._database_url else "sqlite"

        if self.backend == "sqlite":
            assert sqlite_path is not None
            sqlite_path.parent.mkdir(parents=True, exist_ok=True)

        self.init_schema()

    def _connect(self) -> Any:
        if self.backend == "postgresql":
            import psycopg
            from psycopg.rows import dict_row

            return psycopg.connect(self._database_url, row_factory=dict_row, connect_timeout=10)
        assert self._sqlite_path is not None
        conn = sqlite3.connect(str(self._sqlite_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _ph(self) -> str:
        return "%s" if self.backend == "postgresql" else "?"

    def init_schema(self) -> None:
        conn = self._connect()
        try:
            if self.backend == "postgresql":
                with conn.cursor() as cur:
                    cur.execute(_PG_SCHEMA)
                conn.commit()
            else:
                with conn:
                    conn.executescript(_SQLITE_SCHEMA)
        finally:
            conn.close()

    def health_check(self) -> dict[str, Any]:
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1 AS ok")
            row = cur.fetchone()
            ok = row is not None
            return {"backend": self.backend, "ok": ok}
        finally:
            conn.close()

    def create_account(self, account_id: str, username: str, password: str) -> AccountInfo:
        clean_user = username.strip().lower()
        pw_hash = generate_password_hash(password)
        now = _utc_now()
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO web_accounts "
                f"(account_id, username, password_hash, is_guest, created_at) "
                f"VALUES ({p}, {p}, {p}, {p}, {p})",
                (
                    account_id,
                    clean_user,
                    pw_hash,
                    False if self.backend == "postgresql" else 0,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return AccountInfo(
            account_id=account_id,
            username=clean_user,
            is_guest=False,
            created_at=now,
        )

    def ensure_guest_account(self, account_id: str) -> AccountInfo:
        existing = self.get_account_by_id(account_id)
        if existing is not None:
            return existing
        now = _utc_now()
        guest_name = f"guest_{account_id[:8]}"
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            if self.backend == "postgresql":
                cur.execute(
                    f"INSERT INTO web_accounts "
                    f"(account_id, username, password_hash, is_guest, created_at) "
                    f"VALUES ({p}, {p}, NULL, TRUE, {p}) ON CONFLICT (account_id) DO NOTHING",
                    (account_id, guest_name, now),
                )
            else:
                cur.execute(
                    f"INSERT OR IGNORE INTO web_accounts "
                    f"(account_id, username, password_hash, is_guest, created_at) "
                    f"VALUES ({p}, {p}, NULL, 1, {p})",
                    (account_id, guest_name, now),
                )
            conn.commit()
        finally:
            conn.close()
        return AccountInfo(
            account_id=account_id,
            username=guest_name,
            is_guest=True,
            created_at=now,
        )

    def username_exists(self, username: str) -> bool:
        clean_user = username.strip().lower()
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(f"SELECT 1 FROM web_accounts WHERE username = {p}", (clean_user,))
            return cur.fetchone() is not None
        finally:
            conn.close()

    def get_account_by_id(self, account_id: str) -> AccountInfo | None:
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT account_id, username, is_guest, created_at "
                f"FROM web_accounts WHERE account_id = {p}",
                (account_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            return AccountInfo(
                account_id=str(row["account_id"]),
                username=str(row["username"]),
                is_guest=bool(row["is_guest"]),
                created_at=str(row["created_at"]),
            )
        finally:
            conn.close()

    def verify_login(self, username: str, password: str) -> AccountInfo | None:
        clean_user = username.strip().lower()
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT account_id, username, password_hash, is_guest, created_at "
                f"FROM web_accounts WHERE username = {p} AND is_guest = "
                f"{'FALSE' if self.backend == 'postgresql' else '0'}",
                (clean_user,),
            )
            row = cur.fetchone()
            if row is None or not row["password_hash"]:
                return None
            if not check_password_hash(str(row["password_hash"]), password):
                return None
            return AccountInfo(
                account_id=str(row["account_id"]),
                username=str(row["username"]),
                is_guest=False,
                created_at=str(row["created_at"]),
            )
        finally:
            conn.close()

    def save_snapshot(
        self,
        *,
        account_id: str,
        slot_number: int,
        player_name: str,
        label: str,
        mode: str,
        current_level_id: int,
        total_score: int,
        state: dict[str, Any],
    ) -> None:
        now = _utc_now()
        p = self._ph()
        state_json = json.dumps(state)
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"""
                INSERT INTO web_saves (
                    account_id, slot_number, player_name, label, mode,
                    current_level_id, total_score, state_json, updated_at
                )
                VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})
                ON CONFLICT (account_id, slot_number) DO UPDATE SET
                    player_name = EXCLUDED.player_name,
                    label = EXCLUDED.label,
                    mode = EXCLUDED.mode,
                    current_level_id = EXCLUDED.current_level_id,
                    total_score = EXCLUDED.total_score,
                    state_json = EXCLUDED.state_json,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    account_id,
                    slot_number,
                    player_name,
                    label,
                    mode,
                    current_level_id,
                    total_score,
                    state_json,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_slots(self, account_id: str) -> list[dict[str, Any]]:
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"""
                SELECT slot_number, player_name, label, mode,
                       current_level_id, total_score, updated_at
                FROM web_saves
                WHERE account_id = {p}
                ORDER BY slot_number ASC
                """,
                (account_id,),
            )
            return [
                {
                    "slot_number": int(r["slot_number"]),
                    "player_name": str(r["player_name"]),
                    "label": str(r["label"]),
                    "mode": str(r["mode"]),
                    "current_level_id": int(r["current_level_id"]),
                    "total_score": int(r["total_score"]),
                    "updated_at": str(r["updated_at"]),
                }
                for r in cur.fetchall()
            ]
        finally:
            conn.close()

    def load_slot(self, account_id: str, slot_number: int) -> dict[str, Any] | None:
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT state_json FROM web_saves WHERE account_id = {p} AND slot_number = {p}",
                (account_id, slot_number),
            )
            row = cur.fetchone()
            return json.loads(str(row["state_json"])) if row else None
        finally:
            conn.close()

    def delete_slot(self, account_id: str, slot_number: int) -> None:
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"DELETE FROM web_saves WHERE account_id = {p} AND slot_number = {p}",
                (account_id, slot_number),
            )
            conn.commit()
        finally:
            conn.close()

    def get_settings(self, account_id: str) -> dict[str, Any]:
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT settings_json FROM web_settings WHERE account_id = {p}",
                (account_id,),
            )
            row = cur.fetchone()
            if row is None:
                return {
                    "music_volume": 0.55,
                    "sfx_volume": 0.75,
                    "muted": False,
                    "default_mode": "learning",
                }
            return json.loads(str(row["settings_json"]))
        finally:
            conn.close()

    def save_settings(self, account_id: str, settings: dict[str, Any]) -> None:
        now = _utc_now()
        p = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"""
                INSERT INTO web_settings (account_id, settings_json, updated_at)
                VALUES ({p}, {p}, {p})
                ON CONFLICT (account_id) DO UPDATE SET
                    settings_json = EXCLUDED.settings_json,
                    updated_at = EXCLUDED.updated_at
                """,
                (account_id, json.dumps(settings), now),
            )
            conn.commit()
        finally:
            conn.close()
