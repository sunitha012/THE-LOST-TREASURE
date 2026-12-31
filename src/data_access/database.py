"""SQLite database wrapper enforcing foreign keys, migrations, and safe queries."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from config.settings import DATA_DIR, DB_PATH
from src.core.exceptions import DatabaseError

logger = logging.getLogger("the_lost_treasure.database")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    """Encapsulates SQLite connection management and parameterized query helpers."""

    def __init__(self, db_path: Path | str | None = None, schema_path: Path | None = None) -> None:
        self._db_path: str = str(db_path) if db_path is not None else str(DB_PATH)
        self._schema_path: Path = schema_path or (DATA_DIR / "schema.sql")

        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)

        try:
            self._conn = sqlite3.connect(self._db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON;")
            if self._db_path != ":memory:":
                self._conn.execute("PRAGMA journal_mode = WAL;")
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to open SQLite database '{self._db_path}': {exc}") from exc

        self.apply_schema()

    @property
    def path(self) -> str:
        return self._db_path

    def apply_schema(self) -> None:
        """Execute `data/schema.sql` idempotently and record schema version 1."""
        if not self._schema_path.exists():
            raise DatabaseError(f"Schema file missing: {self._schema_path}")
        try:
            schema_sql = self._schema_path.read_text(encoding="utf-8")
            with self._conn:
                self._conn.executescript(schema_sql)
                self._conn.execute("PRAGMA foreign_keys = ON;")
                self._conn.execute(
                    "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                    (1, utc_now_iso()),
                )
            logger.info("SQLite schema verified at %s", self._db_path)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to apply database schema: {exc}") from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Run multiple statements atomically; roll back automatically on errors."""
        try:
            yield self._conn
            self._conn.commit()
        except sqlite3.Error as exc:
            self._conn.rollback()
            raise DatabaseError(f"Database transaction rolled back: {exc}") from exc
        except Exception:
            self._conn.rollback()
            raise

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        """Execute a single parameterized write query inside a transaction."""
        try:
            with self._conn:
                return self._conn.execute(sql, params)
        except sqlite3.Error as exc:
            raise DatabaseError(f"SQL execution failed: {exc}") from exc

    def executemany(self, sql: str, seq_of_params: list[tuple[Any, ...]]) -> None:
        """Execute a parameterized batch write inside one atomic transaction."""
        try:
            with self._conn:
                self._conn.executemany(sql, seq_of_params)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Batch SQL execution failed: {exc}") from exc

    def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        """Return one row matching a parameterized SELECT query, or None."""
        try:
            return self._conn.execute(sql, params).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"SQL fetch_one failed: {exc}") from exc

    def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Return all rows matching a parameterized SELECT query."""
        try:
            return self._conn.execute(sql, params).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"SQL fetch_all failed: {exc}") from exc

    def close(self) -> None:
        """Close the SQLite connection cleanly."""
        self._conn.close()
