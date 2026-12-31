"""REST API blueprint for player sessions, save slots, settings, and story intro."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, session

from src.services.game_session import GameSession
from web.session_helper import (
    APIError,
    get_active_session,
    get_loader,
    get_player_save_manager,
    get_player_token,
    require_json_object,
    serialize_hud,
    sync_session_to_account_store,
    validate_mode,
    validate_player_name,
    validate_slot_number,
)

auth_saves_bp = Blueprint("auth_saves", __name__, url_prefix="/api")

STORY_BEATS: list[dict[str, str]] = [
    {
        "heading": "1998  —  BLACKWOOD MANOR",
        "text": (
            "In the autumn of 1998, renowned explorer Alexander Blackwood vanished "
            "without a trace while searching for a legendary reliquary known as "
            "'The Heart of the Kingdom.' The official report called it an accident at sea."
        ),
    },
    {
        "heading": "WHAT HE LEFT BEHIND",
        "text": (
            "Inside his sealed study lay four fragments of an unfinished trail: "
            "an old treasure map, a mysterious diary, a locked wooden box, "
            "and a letter naming three people he trusted — Richard, Eleanor, and Victor."
        ),
    },
    {
        "heading": "2026  —  THE ANONYMOUS LETTER",
        "text": (
            "Twenty-eight years later, a wax-sealed envelope arrives at your door. "
            "Inside is a single line written in trembling ink: "
            "\"The treasure is not lost. Someone is hiding the truth. "
            "Find the truth before they find you.\""
        ),
    },
    {
        "heading": "YOUR INVESTIGATION BEGINS",
        "text": (
            "Search 15 rooms across 5 chapters, question all three suspects, "
            "and solve clue, aptitude, math, SQL, English, and Python locks "
            "to uncover Alexander Blackwood's final secret."
        ),
    },
]


@auth_saves_bp.get("/session")
def get_session_status() -> Response:
    get_player_token()
    mgr = get_player_save_manager()
    active = get_active_session(required=False)
    settings = mgr.load_audio_and_mode_settings()
    return jsonify({
        "has_save": mgr.has_any_save(),
        "active_game": serialize_hud(active) if active else None,
        "settings": {
            "music_volume": settings["music_volume"],
            "sfx_volume": settings["sfx_volume"],
            "muted": settings["muted"],
            "default_mode": settings["default_mode"].value,
        },
    })


@auth_saves_bp.get("/story-intro")
def get_story_intro() -> Response:
    return jsonify({"beats": STORY_BEATS})


@auth_saves_bp.get("/saves")
def list_saves() -> Response:
    mgr = get_player_save_manager()
    summaries = mgr.list_slot_summaries()
    return jsonify({
        "max_slots": mgr.MAX_SLOTS,
        "slots": [
            {
                "slot_number": s.slot_number,
                "player_name": s.player_name,
                "label": s.label,
                "mode": s.mode.value,
                "current_level_id": s.current_level_id,
                "total_score": s.total_score,
                "updated_at": s.updated_at,
            }
            for s in summaries
        ],
    })


@auth_saves_bp.post("/saves/new")
def create_new_save() -> tuple[Response, int]:
    body = require_json_object()
    name = validate_player_name(body.get("player_name", "Detective"))
    mode = validate_mode(body.get("mode", "learning"))
    slot_num = validate_slot_number(body.get("slot_number", 1))

    mgr = get_player_save_manager()
    state = mgr.create_new_game(name, mode, slot_number=slot_num)
    session["active_slot"] = slot_num
    game_session = GameSession(mgr, get_loader(), state)
    sync_session_to_account_store(game_session)
    return jsonify({"hud": serialize_hud(game_session)}), 201


@auth_saves_bp.post("/saves/load")
def load_save() -> Response:
    body = require_json_object()
    slot_num = validate_slot_number(body.get("slot_number"))
    mgr = get_player_save_manager()
    state = mgr.load_slot(slot_num)
    if state is None:
        raise APIError(f"Save slot {slot_num} is empty.", 404)
    session["active_slot"] = slot_num
    game_session = GameSession(mgr, get_loader(), state)
    return jsonify({"hud": serialize_hud(game_session)})


@auth_saves_bp.post("/saves/save")
def save_current_game() -> Response:
    body = require_json_object()
    game_session = get_active_session(required=True)
    assert game_session is not None
    if "slot_number" in body:
        target_slot = validate_slot_number(body["slot_number"])
        game_session.slot_number = target_slot
        session["active_slot"] = target_slot
    game_session.save()
    sync_session_to_account_store(game_session)
    return jsonify({"saved": True, "hud": serialize_hud(game_session)})


@auth_saves_bp.delete("/saves/<int:slot_number>")
def delete_save(slot_number: int) -> Response:
    slot_num = validate_slot_number(slot_number)
    mgr = get_player_save_manager()
    mgr.delete_slot(slot_num)
    if session.get("active_slot") == slot_num:
        session.pop("active_slot", None)
    return jsonify({"deleted": True, "slot_number": slot_num, "has_save": mgr.has_any_save()})


@auth_saves_bp.get("/settings")
def get_settings() -> Response:
    settings = get_player_save_manager().load_audio_and_mode_settings()
    return jsonify({
        "music_volume": settings["music_volume"],
        "sfx_volume": settings["sfx_volume"],
        "muted": settings["muted"],
        "default_mode": settings["default_mode"].value,
    })


@auth_saves_bp.put("/settings")
def update_settings() -> Response:
    body = require_json_object()
    mgr = get_player_save_manager()
    current = mgr.load_audio_and_mode_settings()

    music_vol = body.get("music_volume", current["music_volume"])
    sfx_vol = body.get("sfx_volume", current["sfx_volume"])
    muted = body.get("muted", current["muted"])
    default_mode = (
        validate_mode(body["default_mode"]) if "default_mode" in body else current["default_mode"]
    )

    if isinstance(music_vol, bool) or not isinstance(music_vol, (int, float)):
        raise APIError("music_volume must be a number between 0 and 1.", 400)
    if isinstance(sfx_vol, bool) or not isinstance(sfx_vol, (int, float)):
        raise APIError("sfx_volume must be a number between 0 and 1.", 400)
    if not isinstance(muted, bool):
        raise APIError("muted must be a boolean.", 400)

    clamped_music = max(0.0, min(1.0, float(music_vol)))
    clamped_sfx = max(0.0, min(1.0, float(sfx_vol)))
    mgr.save_audio_and_mode_settings(
        music_volume=clamped_music,
        sfx_volume=clamped_sfx,
        muted=muted,
        default_mode=default_mode,
    )
    return jsonify({
        "music_volume": round(clamped_music, 3),
        "sfx_volume": round(clamped_sfx, 3),
        "muted": muted,
        "default_mode": default_mode.value,
    })
