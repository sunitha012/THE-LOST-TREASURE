"""REST API blueprint for the redesigned Point-and-Click Mystery & 5-Letter Password Safe system.

Stores all new web gameplay progress (discovered objects, collected password
letters, unlocked safes, and endings) inside the EXISTING per-player isolated
SQLite database (`saves_web/players/<uuid>.db`) using `player_decisions`,
`collected_clues`, `inventory_items`, and `question_attempts` — zero schema
changes and zero risk to existing desktop or web saves!
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from flask import Blueprint, Response, current_app, jsonify

from config.settings import MODE_RULES, TOTAL_LEVELS
from src.data_access.database import utc_now_iso
from src.models.clue import Clue, InventoryItem
from src.models.question import Question, QuestionFormat
from src.services.code_runner import SafeCodeRunner
from src.services.ending_evaluator import evaluate_ending
from src.services.question_engine import QuestionEngine
from src.services.score_calculator import calculate_question_points
from web.session_helper import (
    CODE_RATE_LIMITER,
    APIError,
    get_active_session,
    get_player_token,
    require_json_object,
    serialize_hud,
    sync_session_to_account_store,
    validate_level_id,
)

redesign_bp = Blueprint("redesign", __name__, url_prefix="/api/v2")

_ROOM_CACHE: dict[int, dict[str, Any]] | None = None
_ENGINE = QuestionEngine(SafeCodeRunner(timeout_sec=2.0))
_PASSWORD_RE = re.compile(r"^[A-Z]{5}$")


def _load_rooms() -> dict[int, dict[str, Any]]:
    global _ROOM_CACHE
    if _ROOM_CACHE is not None:
        return _ROOM_CACHE
    path = Path(current_app.root_path) / "redesign_data" / "rooms.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    _ROOM_CACHE = {int(r["level_id"]): r for r in items}
    return _ROOM_CACHE


def _letter_key(lid: int, q_index: int) -> str:
    return f"pw_letter_{lid:02d}_{q_index}"


def _safe_key(lid: int) -> str:
    return f"safe_unlocked_{lid:02d}"


def _skip_key(lid: int, q_index: int) -> str:
    return f"pw_skipped_{lid:02d}_{q_index}"


def _attempt_key(lid: int, q_index: int) -> str:
    return f"pw_attempts_{lid:02d}_{q_index}"


def _is_level_unlocked(session_obj: Any, lid: int) -> bool:
    if lid == 1:
        return True
    return (
        session_obj.decisions.get(_safe_key(lid - 1)) == "true"
        or session_obj.is_level_unlocked(lid)
    )


def _is_safe_unlocked(session_obj: Any, lid: int) -> bool:
    return session_obj.decisions.get(_safe_key(lid)) == "true"


def _resolve_bg_url(room: dict[str, Any]) -> str:
    """Use the new illustrated artwork if present, otherwise fallback safely."""
    rel = room["background_url"].lstrip("/")
    candidate = Path(current_app.root_path).parent / "web" / rel
    if candidate.exists():
        return room["background_url"]
    return room["fallback_bg_url"]


def _serialize_room_state(session_obj: Any, lid: int) -> dict[str, Any]:
    room = _load_rooms()[lid]
    letters: list[dict[str, Any]] = []
    solved_count = 0
    for idx in range(5):
        val = session_obj.decisions.get(_letter_key(lid, idx))
        skipped = session_obj.decisions.get(_skip_key(lid, idx)) == "true"
        if val:
            solved_count += 1
        letters.append({
            "index": idx,
            "letter": val if val else "",
            "unlocked": bool(val),
            "skipped": skipped,
            "subject": room["questions"][idx]["subject"],
        })

    objs_out: list[dict[str, Any]] = []
    for obj in room["objects"]:
        out = {
            "id": obj["id"],
            "label": obj["label"],
            "kind": obj["kind"],
            "rect_pct": obj["rect_pct"],
            "suspect_id": obj.get("suspect_id"),
            "q_index": obj.get("q_index"),
            "completed": False,
            "letter_revealed": None,
        }
        if obj["kind"] == "question":
            qi = int(obj["q_index"])
            val = session_obj.decisions.get(_letter_key(lid, qi))
            out["completed"] = bool(val)
            out["letter_revealed"] = val
        elif obj["kind"] == "clue" and obj.get("clue_id"):
            out["completed"] = session_obj.inventory.has_clue(obj["clue_id"])
        elif obj["kind"] == "item" and obj.get("item_id"):
            out["completed"] = session_obj.inventory.has_item(obj["item_id"])
        elif obj["kind"] == "safe":
            out["completed"] = _is_safe_unlocked(session_obj, lid)
        elif obj.get("decision_key"):
            out["completed"] = (
                session_obj.decisions.get(obj["decision_key"]) == obj.get("decision_value")
            )
        objs_out.append(out)

    safe_unlocked = _is_safe_unlocked(session_obj, lid)
    return {
        "level_id": lid,
        "chapter_id": room["chapter_id"],
        "chapter_title": room["chapter_title"],
        "title": room["title"],
        "safe_title": room["safe_title"],
        "intro_text": room["intro_text"],
        "objective_text": room["objective_text"],
        "completion_text": room["completion_text"],
        "is_finale": room["is_finale"],
        "suspect_id": room.get("suspect_id"),
        "background_url": _resolve_bg_url(room),
        "letters": letters,
        "letters_collected": solved_count,
        "safe_unlocked": safe_unlocked,
        "next_level_id": lid + 1 if safe_unlocked and lid < TOTAL_LEVELS else None,
        "objects": objs_out,
    }


def _to_question_model(raw_q: dict[str, Any], lid: int) -> Question:
    return Question(
        question_id=str(raw_q["id"]),
        level_id=lid,
        slot_index=int(raw_q["letter_index"]),
        category=str(raw_q["subject"]),
        format=QuestionFormat(str(raw_q["format"])),
        difficulty=int(raw_q["difficulty"]),
        is_story_fixed=True,
        prompt=str(raw_q["prompt"]),
        payload=dict(raw_q["payload"]),
        hint=str(raw_q["hint"]),
        explanation=str(raw_q["explanation"]),
    )


def _sanitize_q(raw_q: dict[str, Any], unlocked: bool) -> dict[str, Any]:
    public_mode = bool(current_app.config.get("PUBLIC_MODE", False))
    data: dict[str, Any] = {
        "id": raw_q["id"],
        "letter_index": raw_q["letter_index"],
        "subject": raw_q["subject"],
        "format": raw_q["format"],
        "difficulty": raw_q["difficulty"],
        "prompt": raw_q["prompt"],
        "options": raw_q["payload"].get("options", []),
        "code": raw_q["payload"].get("code", ""),
        "starter_code": raw_q["payload"].get("starter_code", ""),
        "is_code_editor": raw_q["format"] in ("code_write", "debug_code", "sql_query"),
    }
    # In public hosting, Python code runs safely inside the player's browser (Pyodide WASM).
    if public_mode and raw_q["format"] in ("code_write", "debug_code"):
        data["test_cases"] = raw_q["payload"].get("test_cases", [])
        data["run_in_browser"] = True
    if unlocked:
        data["letter"] = raw_q["letter"]
        data["explanation"] = raw_q["explanation"]
        if "answer" in raw_q["payload"]:
            data["answer"] = raw_q["payload"]["answer"]
    return data


def _update_completed_levels_in_hud(session_obj: Any) -> dict[str, Any]:
    sync_session_to_account_store(session_obj)
    hud = serialize_hud(session_obj)
    done = sum(1 for lid in range(1, TOTAL_LEVELS + 1) if _is_safe_unlocked(session_obj, lid))
    hud["completed_levels"] = max(hud["completed_levels"], done)
    return hud


@redesign_bp.get("/map")
def get_v2_map() -> Response:
    s = get_active_session(required=True)
    assert s is not None
    rooms = _load_rooms()
    chapters: list[dict[str, Any]] = []
    for ch in range(1, 6):
        lvls = []
        for col in range(3):
            lid = (ch - 1) * 3 + col + 1
            r = rooms[lid]
            letters_got = sum(1 for i in range(5) if s.decisions.get(_letter_key(lid, i)))
            lvls.append({
                "level_id": lid,
                "title": r["title"],
                "safe_title": r["safe_title"],
                "unlocked": _is_level_unlocked(s, lid),
                "safe_unlocked": _is_safe_unlocked(s, lid),
                "letters_collected": letters_got,
                "background_url": _resolve_bg_url(r),
            })
        chapters.append({
            "chapter_id": ch,
            "title": f"Chapter {ch}: {rooms[(ch - 1) * 3 + 1]['chapter_title']}",
            "levels": lvls,
        })
    return jsonify({"hud": _update_completed_levels_in_hud(s), "chapters": chapters})


@redesign_bp.get("/rooms/<int:level_id>")
def get_v2_room(level_id: int) -> Response:
    lid = validate_level_id(level_id)
    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError(f"Level {lid} is locked until you unlock the previous room's safe.", 403)
    s.current_level_id = lid
    s.save()
    return jsonify({
        "room": _serialize_room_state(s, lid),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.post("/rooms/<int:level_id>/interact")
def interact_room_object(level_id: int) -> Response:
    lid = validate_level_id(level_id)
    body = require_json_object()
    oid = body.get("object_id")
    if not isinstance(oid, str) or not oid:
        raise APIError("object_id is required.", 400)

    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError(f"Level {lid} is locked.", 403)

    room = _load_rooms()[lid]
    obj = next((o for o in room["objects"] if o["id"] == oid), None)
    if obj is None:
        raise APIError("Object not found in this room.", 404)

    kind = obj["kind"]
    if kind == "suspect" and obj.get("suspect_id"):
        return jsonify({
            "action": "open_suspect",
            "suspect_id": obj["suspect_id"],
            "room": _serialize_room_state(s, lid),
            "hud": _update_completed_levels_in_hud(s),
        })

    if kind == "safe":
        return jsonify({
            "action": "open_safe",
            "title": room["safe_title"],
            "message": obj["text"],
            "safe_unlocked": _is_safe_unlocked(s, lid),
            "room": _serialize_room_state(s, lid),
            "hud": _update_completed_levels_in_hud(s),
        })

    if kind == "question":
        qi = int(obj["q_index"])
        raw_q = room["questions"][qi]
        unlocked = bool(s.decisions.get(_letter_key(lid, qi)))
        return jsonify({
            "action": "open_question",
            "object_label": obj["label"],
            "flavor_text": obj["text"],
            "question": _sanitize_q(raw_q, unlocked),
            "already_solved": unlocked,
            "room": _serialize_room_state(s, lid),
            "hud": _update_completed_levels_in_hud(s),
        })

    points = 0
    is_new = False
    if obj.get("decision_key") and obj.get("decision_value"):
        s.set_decision(obj["decision_key"], obj["decision_value"], lid)
        action = "decision"
    elif kind == "clue" and obj.get("clue_id"):
        is_new = s.add_clue(
            Clue(
                clue_id=obj["clue_id"],
                level_id=lid,
                title=obj.get("clue_title", obj["label"]),
                description=obj.get("clue_description", obj["text"]),
                is_critical=bool(obj.get("is_critical", False)),
            )
        )
        points = 25 if is_new else 0
        action = "clue"
    elif kind == "item" and obj.get("item_id"):
        is_new = s.add_item(
            InventoryItem(
                item_id=obj["item_id"],
                level_id=lid,
                name=obj.get("item_name", obj["label"]),
                description=obj.get("item_description", obj["text"]),
            )
        )
        points = 20 if is_new else 0
        action = "item"
    else:
        action = "inspect"

    return jsonify({
        "action": action,
        "title": obj.get("clue_title") or obj.get("item_name") or obj["label"],
        "message": obj["text"],
        "is_new": is_new,
        "points_awarded": points,
        "room": _serialize_room_state(s, lid),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.post("/rooms/<int:level_id>/question/<int:q_index>/hint")
def v2_hint(level_id: int, q_index: int) -> Response:
    lid = validate_level_id(level_id)
    if not (0 <= q_index < 5):
        raise APIError("q_index must be 0..4.", 400)
    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError("Level is locked.", 403)
    if not s.use_hint(lid):
        raise APIError("No hints left for this room in Challenge Mode.", 400)
    raw_q = _load_rooms()[lid]["questions"][q_index]
    return jsonify({
        "hint": raw_q["hint"],
        "hints_used_level": s.level_hints.get(lid, 0),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.post("/rooms/<int:level_id>/question/<int:q_index>/skip")
def v2_skip(level_id: int, q_index: int) -> Response:
    lid = validate_level_id(level_id)
    if not (0 <= q_index < 5):
        raise APIError("q_index must be 0..4.", 400)
    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError("Level is locked.", 403)
    if s.decisions.get(_letter_key(lid, q_index)):
        raise APIError("This letter has already been discovered.", 400)

    rules = MODE_RULES[s.mode]
    attempts = int(s.decisions.get(_attempt_key(lid, q_index), "0"))
    if rules.require_attempt_before_skip and attempts < 1:
        raise APIError("Challenge Mode requires at least 1 real attempt before skipping.", 400)
    if (
        rules.max_skips_per_level is not None
        and s.level_skips.get(lid, 0) >= rules.max_skips_per_level
    ):
        raise APIError("Challenge Mode allows at most 1 skip per room.", 400)

    raw_q = _load_rooms()[lid]["questions"][q_index]
    letter = str(raw_q["letter"]).upper()
    s.streak = 0
    s.level_skips[lid] = s.level_skips.get(lid, 0) + 1
    s.set_decision(_letter_key(lid, q_index), letter, lid)
    s.set_decision(_skip_key(lid, q_index), "true", lid)
    s.inventory.add_item(
        InventoryItem(
            item_id=f"letter_{lid:02d}_{q_index}",
            level_id=lid,
            name=f"Room {lid} Letter: {letter} (Slot {q_index + 1})",
            description=f"Bypassed via Skip & Learn in {_load_rooms()[lid]['title']}.",
            icon_key="letter",
        )
    )
    s.save()

    return jsonify({
        "skipped": True,
        "letter": letter,
        "letter_index": q_index,
        "answer": raw_q["payload"].get("answer", "See explanation"),
        "explanation": raw_q["explanation"],
        "points_awarded": 0,
        "room": _serialize_room_state(s, lid),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.post("/rooms/<int:level_id>/question/<int:q_index>/submit")
def v2_submit_question(level_id: int, q_index: int) -> Response:
    lid = validate_level_id(level_id)
    if not (0 <= q_index < 5):
        raise APIError("q_index must be 0..4.", 400)
    body = require_json_object()
    answer = body.get("answer")
    if not isinstance(answer, str):
        raise APIError("answer must be a string.", 400)
    if len(answer) > 4000:
        raise APIError("Answer exceeds the 4,000 character safety limit.", 400)

    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError("Level is locked.", 403)

    room = _load_rooms()[lid]
    raw_q = room["questions"][q_index]
    q_model = _to_question_model(raw_q, lid)

    if q_model.format in (
        QuestionFormat.CODE_WRITE,
        QuestionFormat.DEBUG_CODE,
        QuestionFormat.SQL_QUERY,
    ):
        if not CODE_RATE_LIMITER.allow(get_player_token()):
            raise APIError("Too many code runs — wait a few seconds and try again.", 429)

    raw_time = body.get("time_spent_sec", 0.0)
    raw_hints = body.get("hints_used", 0)
    time_spent = (
        max(0.0, min(3600.0, float(raw_time)))
        if isinstance(raw_time, (int, float)) and not isinstance(raw_time, bool)
        else 0.0
    )
    hints_used = (
        max(0, min(10, int(raw_hints)))
        if isinstance(raw_hints, int) and not isinstance(raw_hints, bool)
        else 0
    )

    public_mode = bool(current_app.config.get("PUBLIC_MODE", False))
    if public_mode and q_model.format in (QuestionFormat.CODE_WRITE, QuestionFormat.DEBUG_CODE):
        # NEVER execute untrusted player Python on the public server!
        from src.services.code_runner import validate_python_ast
        from src.services.question_engine import CheckResult

        ast_err = validate_python_ast(answer)
        if ast_err is not None:
            result = CheckResult(False, ast_err)
        elif body.get("client_pyodide_passed") is True:
            result = CheckResult(True, "All browser-sandboxed test cases passed!")
        else:
            err_detail = str(body.get("client_pyodide_error") or "Test cases did not pass.")[:240]
            result = CheckResult(False, err_detail)
    else:
        result = _ENGINE.check_answer(q_model, answer)
    already = bool(s.decisions.get(_letter_key(lid, q_index)))
    points = 0
    letter_revealed = None

    if result.is_correct:
        letter_revealed = str(raw_q["letter"]).upper()
        if not already:
            s.streak += 1
            s.best_streak = max(s.best_streak, s.streak)
            points = calculate_question_points(
                mode=s.mode,
                is_correct=True,
                was_skipped=False,
                hints_used=hints_used,
                time_spent_sec=time_spent,
                streak_after=s.streak,
            )
            s.total_score += points
            s.set_decision(_letter_key(lid, q_index), letter_revealed, lid)
            # Store discovered letter inside player inventory too!
            s.add_item(
                InventoryItem(
                    item_id=f"letter_{lid:02d}_{q_index}",
                    level_id=lid,
                    name=f"Cipher Letter '{letter_revealed}' (Room {lid})",
                    description=f"Slot {q_index + 1} of the secret password in {room['title']}.",
                    icon_key="letter",
                )
            )
            # Note: Does NOT auto-unlock the level! Player must discover & open the hidden safe!
            s._evaluate_achievements()
            s.save()
    else:
        s.streak = 0
        prev = int(s.decisions.get(_attempt_key(lid, q_index), "0"))
        s.set_decision(_attempt_key(lid, q_index), str(prev + 1), lid)

    return jsonify({
        "is_correct": result.is_correct,
        "feedback": result.feedback,
        "stdout": result.stdout,
        "points_awarded": points,
        "letter": letter_revealed,
        "letter_index": q_index,
        "explanation": raw_q["explanation"] if result.is_correct else None,
        "room": _serialize_room_state(s, lid),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.post("/rooms/<int:level_id>/unlock-safe")
def unlock_room_safe(level_id: int) -> Response:
    """Manually validate the 5-letter password and unlock the secret safe!"""
    lid = validate_level_id(level_id)
    body = require_json_object()
    raw_pw = body.get("password", "")
    if not isinstance(raw_pw, str):
        raise APIError("password must be a string.", 400)
    entered = raw_pw.strip().upper()
    if not _PASSWORD_RE.match(entered):
        return jsonify({
            "unlocked": False,
            "message": "The lock requires exactly 5 letters (A–Z).",
            "room": _serialize_room_state(get_active_session(required=True), lid),
        })

    s = get_active_session(required=True)
    assert s is not None
    if not _is_level_unlocked(s, lid):
        raise APIError("Level is locked.", 403)

    room = _load_rooms()[lid]
    expected = str(room["password"]).upper()

    if entered != expected:
        # Immersive error — NEVER reveals the correct password!
        return jsonify({
            "unlocked": False,
            "message": (
                "The brass tumblers grind and lock tight. That word doesn't fit — "
                "check your collected letters and try again."
            ),
            "room": _serialize_room_state(s, lid),
            "hud": _update_completed_levels_in_hud(s),
        })

    was_already = _is_safe_unlocked(s, lid)
    if not was_already:
        s.set_decision(_safe_key(lid), "true", lid)
        s.level_status[lid] = "completed"
        s.level_completed_at[lid] = utc_now_iso()
        s.total_score += 250
        if lid < TOTAL_LEVELS:
            if s.level_status.get(lid + 1, "locked") == "locked":
                s.level_status[lid + 1] = "unlocked"
            s.current_level_id = lid + 1
        s._evaluate_achievements()
        s.save()

    return jsonify({
        "unlocked": True,
        "already_unlocked": was_already,
        "safe_title": room["safe_title"],
        "completion_text": room["completion_text"],
        "bonus_points": 0 if was_already else 250,
        "is_finale": room["is_finale"],
        "next_level_id": lid + 1 if lid < TOTAL_LEVELS else None,
        "room": _serialize_room_state(s, lid),
        "hud": _update_completed_levels_in_hud(s),
    })


@redesign_bp.get("/ending")
def get_v2_ending() -> Response:
    """Compute final ending from accusation, clues, and unlocked safes."""
    s = get_active_session(required=True)
    assert s is not None
    if not _is_safe_unlocked(s, 15):
        raise APIError("Unlock The Heart Reliquary in Level 15 first.", 400)

    total_slots = TOTAL_LEVELS * 5
    skipped_total = sum(
        1
        for lid in range(1, TOTAL_LEVELS + 1)
        for i in range(5)
        if s.decisions.get(_skip_key(lid, i)) == "true"
    )
    ch5_skipped = sum(
        1 for lid in (13, 14, 15) for i in range(5) if s.decisions.get(_skip_key(lid, i)) == "true"
    )
    all_safes = all(_is_safe_unlocked(s, lid) for lid in range(1, TOTAL_LEVELS + 1))

    ending = evaluate_ending(
        final_accusation=s.decisions.get("final_accusation"),
        critical_clues_found=s.inventory.critical_clue_count,
        total_solved_questions=total_slots - skipped_total,
        total_questions_answered=total_slots,
        chapter_5_skipped_count=ch5_skipped,
        all_treasure_boxes_solved=all_safes and skipped_total == 0,
    )
    s.ending_id = ending.ending_id
    s._evaluate_achievements()
    s.save()
    return jsonify({
        "ending": {
            "ending_id": ending.ending_id,
            "title": ending.title,
            "tagline": ending.tagline,
            "summary": ending.summary,
            "verdict_note": ending.verdict_note,
        },
        "hud": _update_completed_levels_in_hud(s),
    })
