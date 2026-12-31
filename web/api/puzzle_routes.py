"""REST API blueprint for 5-digit Mystery Box puzzles, hints, Skip & Learn, and safe execution.

Security highlights:
- Correct answers, expected SQL rows, and test-case expectations are NEVER
  sent to the browser until a digit is legitimately solved or skipped.
- Python/SQL submissions are capped at 4,000 characters and rate-limited per
  browser session (15 submissions / 60s).
- Python runs via `SafeCodeRunner` (AST allow-list + isolated subprocess +
  stripped builtins + 2s timeout + empty temp directory).
- SQL runs in a fresh read-only `:memory:` SQLite database (`PRAGMA query_only = ON`).
"""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify

from config.settings import MODE_RULES, TOTAL_LEVELS
from src.models.puzzle import DigitState
from src.models.question import Question, QuestionFormat
from src.services.code_runner import SafeCodeRunner
from src.services.question_engine import QuestionEngine
from web.session_helper import (
    CODE_RATE_LIMITER,
    APIError,
    get_active_session,
    get_loader,
    get_player_save_manager,
    get_player_token,
    require_json_object,
    serialize_hud,
    validate_level_id,
)

puzzle_bp = Blueprint("puzzle", __name__, url_prefix="/api")

_CODE_ENGINE = QuestionEngine(SafeCodeRunner(timeout_sec=2.0))


def _sanitize_question(q: Question, state: DigitState) -> dict[str, Any]:
    """Serialize question metadata WITHOUT leaking answers or expected outputs."""
    data: dict[str, Any] = {
        "question_id": q.question_id,
        "slot_index": q.slot_index,
        "category": q.category,
        "format": q.format.value,
        "difficulty": q.difficulty,
        "prompt": q.prompt,
        "options": q.options,
        "code": q.code_snippet,
        "starter_code": q.starter_code,
        "is_text_editor": q.is_text_editor_format,
    }
    # Reveal explanation only once the digit is no longer locked.
    if state != DigitState.LOCKED:
        data["explanation"] = q.explanation
        if "answer" in q.payload:
            data["answer"] = q.payload["answer"]
    return data


def _serialize_box_state(game_session: Any, level_id: int) -> dict[str, Any]:
    lvl = get_loader().load_level(level_id)
    box = game_session.get_box(level_id)
    questions = get_loader().load_level_questions(get_player_save_manager().questions, level_id)
    rules = MODE_RULES[game_session.mode]
    digits = []
    for i in range(box.digit_count):
        st = box.get_state(i)
        digits.append({
            "index": i,
            "state": st.value,
            "digit": box.get_digit(i),
            "attempts": box.get_attempts(i),
        })
    return {
        "level_id": level_id,
        "box_title": lvl.box_title,
        "box_description": lvl.box_description,
        "is_unlocked": box.is_unlocked,
        "is_finale": lvl.is_finale,
        "completion_text": lvl.completion_text,
        "mode": game_session.mode.value,
        "time_limit_seconds": rules.time_limit_seconds,
        "hints_used_level": game_session.level_hints.get(level_id, 0),
        "max_hints_level": rules.max_hints_per_level,
        "skips_used_level": game_session.level_skips.get(level_id, 0),
        "max_skips_level": rules.max_skips_per_level,
        "digits": digits,
        "questions": [
            _sanitize_question(q, box.get_state(q.slot_index)) for q in questions
        ],
    }


def _load_slot_question(level_id: int, slot_index: int) -> Question:
    if not (0 <= slot_index < 5):
        raise APIError("slot_index must be between 0 and 4.", 400)
    questions = get_loader().load_level_questions(get_player_save_manager().questions, level_id)
    if slot_index >= len(questions):
        raise APIError("Question slot not found.", 404)
    return questions[slot_index]


@puzzle_bp.get("/levels/<int:level_id>/puzzle")
def get_puzzle(level_id: int) -> Response:
    lid = validate_level_id(level_id)
    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)
    return jsonify({
        "puzzle": _serialize_box_state(game_session, lid),
        "hud": serialize_hud(game_session),
    })


@puzzle_bp.post("/levels/<int:level_id>/puzzle/<int:slot_index>/hint")
def request_hint(level_id: int, slot_index: int) -> Response:
    lid = validate_level_id(level_id)
    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)

    q = _load_slot_question(lid, slot_index)
    if not game_session.use_hint(lid):
        raise APIError("No hints remaining for this level in Challenge Mode.", 400)
    return jsonify({
        "hint": q.hint,
        "hints_used_level": game_session.level_hints.get(lid, 0),
        "hud": serialize_hud(game_session),
    })


@puzzle_bp.post("/levels/<int:level_id>/puzzle/<int:slot_index>/skip")
def skip_question(level_id: int, slot_index: int) -> Response:
    lid = validate_level_id(level_id)
    body = require_json_object()
    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)

    q = _load_slot_question(lid, slot_index)
    box = game_session.get_box(lid)
    if box.get_state(slot_index) != DigitState.LOCKED:
        raise APIError("This digit is already unlocked.", 400)

    allowed, reason = game_session.can_skip(lid, slot_index)
    if not allowed:
        raise APIError(reason, 400)

    time_spent = max(0.0, min(3600.0, float(body.get("time_spent_sec", 0.0))))
    hints_used = max(0, min(10, int(body.get("hints_used", 0))))

    _, completed, new_badges = game_session.record_question_result(
        level_id=lid,
        question_id=q.question_id,
        category=q.category,
        digit_index=slot_index,
        digit_value=q.digit_value,
        submitted_answer="",
        is_correct=False,
        was_skipped=True,
        hints_used_on_question=hints_used,
        time_spent_sec=time_spent,
    )
    return jsonify({
        "skipped": True,
        "digit": q.digit_value,
        "answer": q.payload.get("answer", "See explanation"),
        "explanation": q.explanation,
        "points_awarded": 0,
        "level_completed": completed,
        "next_level_id": lid + 1 if completed and lid < TOTAL_LEVELS else None,
        "achievements_unlocked": [b["title"] for b in new_badges],
        "puzzle": _serialize_box_state(game_session, lid),
        "hud": serialize_hud(game_session),
    })


@puzzle_bp.post("/levels/<int:level_id>/puzzle/<int:slot_index>/submit")
def submit_answer(level_id: int, slot_index: int) -> Response:
    lid = validate_level_id(level_id)
    body = require_json_object()
    answer = body.get("answer")
    if not isinstance(answer, str):
        raise APIError("answer must be a string.", 400)
    if len(answer) > 4000:
        raise APIError("answer exceeds the 4,000 character safety limit.", 400)

    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)

    q = _load_slot_question(lid, slot_index)
    box = game_session.get_box(lid)
    if box.get_state(slot_index) == DigitState.SOLVED:
        return jsonify({
            "already_solved": True,
            "is_correct": True,
            "feedback": "This digit is already solved.",
            "explanation": q.explanation,
            "puzzle": _serialize_box_state(game_session, lid),
            "hud": serialize_hud(game_session),
        })

    # Rate-limit isolated Python/SQL code execution per player session.
    if q.format in (QuestionFormat.CODE_WRITE, QuestionFormat.DEBUG_CODE, QuestionFormat.SQL_QUERY):
        if not CODE_RATE_LIMITER.allow(get_player_token()):
            raise APIError(
                "Too many code submissions — please wait a few seconds before trying again.",
                429,
            )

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

    result = _CODE_ENGINE.check_answer(q, answer)
    points, completed, new_badges = game_session.record_question_result(
        level_id=lid,
        question_id=q.question_id,
        category=q.category,
        digit_index=slot_index,
        digit_value=q.digit_value,
        submitted_answer=answer,
        is_correct=result.is_correct,
        was_skipped=False,
        hints_used_on_question=hints_used,
        time_spent_sec=time_spent,
    )

    payload: dict[str, Any] = {
        "is_correct": result.is_correct,
        "feedback": result.feedback,
        "stdout": result.stdout,
        "points_awarded": points,
        "level_completed": completed,
        "next_level_id": lid + 1 if completed and lid < TOTAL_LEVELS else None,
        "achievements_unlocked": [b["title"] for b in new_badges],
        "puzzle": _serialize_box_state(game_session, lid),
        "hud": serialize_hud(game_session),
    }
    if result.is_correct:
        payload["digit"] = q.digit_value
        payload["explanation"] = q.explanation
    return jsonify(payload)
