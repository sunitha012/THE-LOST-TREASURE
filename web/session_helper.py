"""Per-player session isolation, validation helpers, and code-execution rate limiter.

Key security design:
- Each browser/phone receives a cryptographically random UUIDv4 stored in an
  HTTP-only signed Flask session cookie.
- Each player gets their OWN SQLite file (`saves_web/players/<uuid>.db`), so
  two devices can NEVER read, overwrite, or delete each other's save slots.
  This also reuses the desktop `SaveManager` and `GameSession` untouched.
- Strict input validation helpers guard every API endpoint.
"""

from __future__ import annotations

import re
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from flask import current_app, g, request, session

from config.settings import TOTAL_LEVELS, GameMode
from src.data_access.database import Database
from src.data_access.level_loader import LevelLoader
from src.data_access.save_manager import SaveManager
from src.services.game_session import GameSession
from web.db import _ensure_seeded

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9 _\-.']{1,32}$")
ALLOWED_SUSPECTS = frozenset({"richard", "eleanor", "victor"})


class APIError(Exception):
    """Structured API error converted cleanly to JSON responses."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class RateLimiter:
    """Simple sliding-window per-player rate limiter for expensive endpoints."""

    def __init__(self, max_requests: int = 15, window_seconds: float = 60.0) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self._max_requests:
            return False
        bucket.append(now)
        return True


CODE_RATE_LIMITER = RateLimiter(max_requests=15, window_seconds=60.0)


def get_player_token() -> str:
    """Return this browser's validated UUIDv4 player token, creating one if needed."""
    token = session.get("player_token")
    if isinstance(token, str) and _UUID_RE.match(token):
        return token
    new_token = str(uuid.uuid4())
    session["player_token"] = new_token
    session.permanent = True
    return new_token


def get_player_db_path() -> Path:
    """Return the isolated SQLite file path for the current browser session."""
    token = get_player_token()
    if not _UUID_RE.match(token):
        raise APIError("Invalid session token.", 400)
    base_db = Path(current_app.config["DB_PATH"])
    players_dir = base_db.parent / "players"
    players_dir.mkdir(parents=True, exist_ok=True)
    # Resolve strictly inside players_dir to eliminate any path traversal risk.
    target = (players_dir / f"{token}.db").resolve()
    if target.parent != players_dir.resolve():
        raise APIError("Invalid player database path.", 400)
    return target


def get_player_save_manager() -> SaveManager:
    """Open (and cache on `g`) the current player's isolated SaveManager.

    When PostgreSQL is active (`AccountStore.backend == "postgresql"`), any
    missing local ephemeral SQLite cache is automatically hydrated from the
    durable `web_saves` table in PostgreSQL on the first request after a
    Render restart or on a second device (phone + laptop).
    """
    if "tlt_player_mgr" not in g:
        db_path = get_player_db_path()
        existed = db_path.exists()
        db = Database(db_path)
        _ensure_seeded(db, Path(current_app.config["DATA_DIR"]))
        mgr = SaveManager(db)
        store = current_app.extensions.get("tlt_account_store")
        if store is not None and store.backend == "postgresql" and not existed:
            _hydrate_from_account_store(store, get_player_token(), mgr)
        g.tlt_player_db = db
        g.tlt_player_mgr = mgr
    return g.tlt_player_mgr


def _hydrate_from_account_store(store: Any, account_id: str, mgr: SaveManager) -> None:
    """Restore saved slots from PostgreSQL into the ephemeral local cache."""
    for summary in store.list_slots(account_id):
        slot_num = int(summary["slot_number"])
        snap = store.load_slot(account_id, slot_num)
        if not snap:
            continue
        state = mgr.create_new_game(
            player_name=str(summary["player_name"]),
            mode=GameMode(str(summary["mode"])),
            slot_number=slot_num,
            label=str(summary["label"]),
        )
        save_id = int(state["slot"]["id"])
        mgr.saves.save_snapshot(
            save_id,
            slot_data=snap["slot_data"],
            levels=snap.get("levels", []),
            clues=snap.get("clues", []),
            inventory=snap.get("inventory", []),
            decisions=snap.get("decisions", []),
            achievements=snap.get("achievements", []),
        )


def sync_session_to_account_store(game_session: GameSession) -> None:
    """Mirror active session snapshot into PostgreSQL when configured."""
    store = current_app.extensions.get("tlt_account_store")
    if store is None or store.backend != "postgresql":
        return
    account_id = get_player_token()
    store.ensure_guest_account(account_id)
    levels_payload = []
    for lid in range(1, TOTAL_LEVELS + 1):
        status = game_session.level_status.get(lid, "locked")
        if status == "locked" and lid not in game_session.boxes:
            continue
        states, codes, attempts = game_session.get_box(lid).to_dicts()
        levels_payload.append({
            "level_id": lid,
            "status": status,
            "lock_digits": states,
            "lock_codes": codes,
            "digit_attempts": attempts,
            "hints_used": game_session.level_hints.get(lid, 0),
            "skips_used": game_session.level_skips.get(lid, 0),
            "completed_at": game_session.level_completed_at.get(lid),
        })
    chapter = ((game_session.current_level_id - 1) // 3) + 1
    label = f"Slot {game_session.slot_number} — Ch {chapter} • Lv {game_session.current_level_id}"
    snap = {
        "slot_data": {
            "label": label,
            "mode": game_session.mode.value,
            "current_level_id": game_session.current_level_id,
            "total_score": game_session.total_score,
            "streak": game_session.streak,
            "best_streak": game_session.best_streak,
            "total_hints_used": game_session.total_hints_used,
            "total_time_sec": int(game_session.total_time_sec),
            "ending_id": game_session.ending_id,
        },
        "levels": levels_payload,
        "clues": [
            {
                "clue_id": c.clue_id,
                "level_id": c.level_id,
                "title": c.title,
                "description": c.description,
                "is_critical": c.is_critical,
                "collected_at": c.collected_at,
            }
            for c in game_session.inventory.clues
        ],
        "inventory": [
            {
                "item_id": i.item_id,
                "level_id": i.level_id,
                "name": i.name,
                "description": i.description,
                "icon_key": i.icon_key,
                "acquired_at": i.acquired_at,
            }
            for i in game_session.inventory.items
        ],
        "decisions": [
            {
                "decision_key": k,
                "decision_value": v,
                "level_id": game_session.decision_levels.get(k, game_session.current_level_id),
            }
            for k, v in game_session.decisions.items()
        ],
        "achievements": sorted(game_session.achievements),
    }
    store.save_snapshot(
        account_id=account_id,
        slot_number=game_session.slot_number,
        player_name=game_session.player_name,
        label=label,
        mode=game_session.mode.value,
        current_level_id=game_session.current_level_id,
        total_score=game_session.total_score,
        state=snap,
    )


def close_player_db(exception: BaseException | None = None) -> None:  # noqa: ARG001
    """Close the current request's player-specific SQLite connection."""
    db: Database | None = g.pop("tlt_player_db", None)
    g.pop("tlt_player_mgr", None)
    if db is not None:
        db.close()


def get_loader() -> LevelLoader:
    return current_app.extensions["tlt_loader"]


def get_active_session(*, required: bool = True) -> GameSession | None:
    """Load the active GameSession bound to this browser's `active_slot`."""
    mgr = get_player_save_manager()
    slot_num = session.get("active_slot")
    state = None
    if isinstance(slot_num, int) and 1 <= slot_num <= SaveManager.MAX_SLOTS:
        state = mgr.load_slot(slot_num)
    if state is None:
        state = mgr.load_latest()
        if state is not None:
            session["active_slot"] = int(state["slot"]["slot_number"])
    if state is None:
        if required:
            raise APIError("No active game found. Start or load a save slot first.", 404)
        return None
    return GameSession(mgr, get_loader(), state)


def serialize_hud(game_session: GameSession) -> dict[str, Any]:
    """Return compact HUD state shared across room, puzzle, and dialogue responses."""
    chapter_id = ((game_session.current_level_id - 1) // 3) + 1
    return {
        "player_name": game_session.player_name,
        "slot_number": game_session.slot_number,
        "mode": game_session.mode.value,
        "current_level_id": game_session.current_level_id,
        "chapter_id": chapter_id,
        "total_score": game_session.total_score,
        "streak": game_session.streak,
        "best_streak": game_session.best_streak,
        "clues_count": len(game_session.inventory.clues),
        "critical_clues_count": game_session.inventory.critical_clue_count,
        "items_count": len(game_session.inventory.items),
        "completed_levels": game_session.completed_count,
        "total_levels": TOTAL_LEVELS,
        "achievements_count": len(game_session.achievements),
        "ending_id": game_session.ending_id,
    }


def require_json_object() -> dict[str, Any]:
    """Parse request body as a JSON object or raise a clean 400 APIError."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise APIError("Request body must be a valid JSON object.", 400)
    return payload


def validate_slot_number(raw: Any) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or not (1 <= raw <= 3):
        raise APIError("slot_number must be an integer between 1 and 3.", 400)
    return raw


def validate_player_name(raw: Any) -> str:
    if not isinstance(raw, str):
        raise APIError("player_name must be a string.", 400)
    cleaned = raw.strip()
    if not _SAFE_NAME_RE.match(cleaned):
        raise APIError(
            "player_name must be 1–32 characters (letters, numbers, spaces, _ - . ').",
            400,
        )
    return cleaned


def validate_mode(raw: Any) -> GameMode:
    if not isinstance(raw, str) or raw not in ("learning", "challenge"):
        raise APIError("mode must be 'learning' or 'challenge'.", 400)
    return GameMode(raw)


def validate_level_id(level_id: int) -> int:
    if not (1 <= level_id <= TOTAL_LEVELS):
        raise APIError(f"level_id must be between 1 and {TOTAL_LEVELS}.", 400)
    return level_id


def validate_suspect_id(suspect_id: str) -> str:
    if suspect_id not in ALLOWED_SUSPECTS:
        raise APIError("Unknown suspect ID.", 404)
    return suspect_id
