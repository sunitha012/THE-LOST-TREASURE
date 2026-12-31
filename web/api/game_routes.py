"""REST API blueprint for Chapter Map, Room Exploration, Suspects, Journal, and Ending."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Blueprint, Response, current_app, jsonify

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.models.clue import Clue, InventoryItem
from web.session_helper import (
    APIError,
    get_active_session,
    get_loader,
    require_json_object,
    serialize_hud,
    validate_level_id,
    validate_suspect_id,
)

game_bp = Blueprint("game", __name__, url_prefix="/api")

CHAPTER_TITLES = {
    1: "Chapter 1: Mansion Mystery",
    2: "Chapter 2: Secrets of the Past",
    3: "Chapter 3: Three Suspects",
    4: "Chapter 4: Hidden Island",
    5: "Chapter 5: Final Revelation",
}


def _hotspot_to_dict(spot: Any, game_session: Any) -> dict[str, Any]:
    x, y, w, h = spot.rect
    collected = bool(
        (spot.clue_id and game_session.inventory.has_clue(spot.clue_id))
        or (spot.item_id and game_session.inventory.has_item(spot.item_id))
    )
    decision_selected = bool(
        spot.decision_key is not None
        and game_session.decisions.get(spot.decision_key) == spot.decision_value
    )
    return {
        "id": spot.hotspot_id,
        "label": spot.label,
        "kind": spot.kind,
        "sprite_url": f"/assets/{spot.sprite_key}.png" if spot.sprite_key else None,
        "suspect_id": spot.suspect_id,
        "collected": collected,
        "decision_selected": decision_selected,
        # Responsive percentage bounds mapped from the 1280x720 desktop room canvas.
        "bounds_pct": {
            "left": round((x / VIRTUAL_WIDTH) * 100.0, 2),
            "top": round((y / VIRTUAL_HEIGHT) * 100.0, 2),
            "width": round((w / VIRTUAL_WIDTH) * 100.0, 2),
            "height": round((h / VIRTUAL_HEIGHT) * 100.0, 2),
        },
    }


@game_bp.get("/map")
def get_chapter_map() -> Response:
    game_session = get_active_session(required=True)
    assert game_session is not None
    loader = get_loader()
    chapters: list[dict[str, Any]] = []
    for ch in range(1, 6):
        levels_out: list[dict[str, Any]] = []
        for col in range(3):
            lid = (ch - 1) * 3 + col + 1
            lvl = loader.load_level(lid)
            box = game_session.get_box(lid)
            levels_out.append({
                "level_id": lid,
                "title": lvl.title,
                "subtitle": lvl.subtitle,
                "unlocked": game_session.is_level_unlocked(lid),
                "completed": game_session.is_level_completed(lid),
                "digits_solved": box.solved_count,
                "digits_bypassed": box.bypassed_count,
                "digits_total": box.digit_count,
            })
        chapters.append({
            "chapter_id": ch,
            "title": CHAPTER_TITLES[ch],
            "levels": levels_out,
        })
    return jsonify({"hud": serialize_hud(game_session), "chapters": chapters})


@game_bp.get("/levels/<int:level_id>")
def get_level_room(level_id: int) -> Response:
    lid = validate_level_id(level_id)
    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)

    lvl = get_loader().load_level(lid)
    box = game_session.get_box(lid)
    game_session.current_level_id = lid
    game_session.save()

    return jsonify({
        "hud": serialize_hud(game_session),
        "level": {
            "level_id": lvl.level_id,
            "chapter_id": lvl.chapter_id,
            "chapter_title": lvl.chapter_title,
            "title": lvl.title,
            "subtitle": lvl.subtitle,
            "background_url": f"/assets/{lvl.background_key}",
            "intro_text": lvl.intro_text,
            "objective_text": lvl.objective_text,
            "completion_text": lvl.completion_text,
            "box_title": lvl.box_title,
            "box_progress": f"{box.solved_count + box.bypassed_count}/{box.digit_count}",
            "is_finale": lvl.is_finale,
            "suspect_id": lvl.suspect_id,
            "hotspots": [_hotspot_to_dict(h, game_session) for h in lvl.hotspots],
        },
    })


@game_bp.post("/levels/<int:level_id>/hotspot")
def click_hotspot(level_id: int) -> Response:
    lid = validate_level_id(level_id)
    body = require_json_object()
    hotspot_id = body.get("hotspot_id")
    if not isinstance(hotspot_id, str) or not hotspot_id:
        raise APIError("hotspot_id is required.", 400)

    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.is_level_unlocked(lid):
        raise APIError(f"Level {lid} is still locked.", 403)

    lvl = get_loader().load_level(lid)
    spot = next((h for h in lvl.hotspots if h.hotspot_id == hotspot_id), None)
    if spot is None:
        raise APIError("Unknown hotspot for this level.", 404)

    action = "inspect"
    message = spot.inspect_text
    points_awarded = 0
    is_new = False

    if spot.kind == "box":
        action = "open_box"
    elif spot.kind == "suspect" and spot.suspect_id:
        action = "open_suspect"
    elif spot.decision_key and spot.decision_value:
        game_session.set_decision(spot.decision_key, spot.decision_value, lid)
        action = "decision"
    elif spot.kind == "clue" and spot.clue_id:
        is_new = game_session.add_clue(
            Clue(
                clue_id=spot.clue_id,
                level_id=lid,
                title=spot.clue_title or spot.label,
                description=spot.clue_description or spot.inspect_text,
                is_critical=spot.is_critical_clue,
            )
        )
        points_awarded = 25 if is_new else 0
        action = "clue"
    elif spot.kind == "item" and spot.item_id:
        is_new = game_session.add_item(
            InventoryItem(
                item_id=spot.item_id,
                level_id=lid,
                name=spot.item_name or spot.label,
                description=spot.item_description or spot.inspect_text,
            )
        )
        points_awarded = 20 if is_new else 0
        action = "item"

    return jsonify({
        "action": action,
        "title": spot.clue_title or spot.item_name or spot.label,
        "message": message,
        "is_new": is_new,
        "points_awarded": points_awarded,
        "suspect_id": spot.suspect_id,
        "hotspots": [_hotspot_to_dict(h, game_session) for h in lvl.hotspots],
        "hud": serialize_hud(game_session),
    })


def _serialize_node(suspect: Any, node: Any, game_session: Any) -> dict[str, Any]:
    choices = []
    for idx, ch in enumerate(node.choices):
        unlocked = (
            ch.requires_clue is None
            or game_session.inventory.has_clue(ch.requires_clue)
        )
        choices.append({
            "index": idx,
            "label": ch.label,
            "unlocked": unlocked,
            "requires_clue": ch.requires_clue,
        })
    new_portrait = (
        Path(current_app.root_path)
        / "static"
        / "art"
        / "characters"
        / f"{suspect.suspect_id}.png"
    )
    portrait_url = (
        f"/static/art/characters/{suspect.suspect_id}.png"
        if new_portrait.exists()
        else f"/assets/{suspect.portrait_key}.png"
    )
    return {
        "suspect_id": suspect.suspect_id,
        "name": suspect.name,
        "role": suspect.role,
        "portrait_url": portrait_url,
        "node_id": node.node_id,
        "speaker": node.speaker,
        "mood": node.mood,
        "text": node.text,
        "choices": choices,
    }


@game_bp.get("/suspects/<suspect_id>")
def get_suspect(suspect_id: str) -> Response:
    sid = validate_suspect_id(suspect_id)
    game_session = get_active_session(required=True)
    assert game_session is not None
    suspect = get_loader().load_suspect(sid)
    node = suspect.get_node(suspect.start_node_id)
    return jsonify({"node": _serialize_node(suspect, node, game_session)})


@game_bp.post("/suspects/<suspect_id>/choose")
def choose_dialogue_option(suspect_id: str) -> Response:
    sid = validate_suspect_id(suspect_id)
    body = require_json_object()
    node_id = body.get("node_id")
    choice_index = body.get("choice_index")
    level_id = validate_level_id(int(body.get("level_id", 7)))

    if not isinstance(node_id, str) or isinstance(choice_index, bool) or not isinstance(
        choice_index, int
    ):
        raise APIError("node_id (str) and choice_index (int) are required.", 400)

    game_session = get_active_session(required=True)
    assert game_session is not None
    suspect = get_loader().load_suspect(sid)
    if node_id not in suspect.nodes:
        raise APIError("Invalid dialogue node.", 400)
    node = suspect.nodes[node_id]
    if not (0 <= choice_index < len(node.choices)):
        raise APIError("Invalid choice_index.", 400)

    choice = node.choices[choice_index]
    # Enforce clue gating strictly server-side.
    if choice.requires_clue and not game_session.inventory.has_clue(choice.requires_clue):
        raise APIError("Required clue has not been discovered yet.", 403)

    if choice.decision_key and choice.decision_value:
        game_session.set_decision(choice.decision_key, choice.decision_value, level_id)

    clue_granted = None
    if choice.grants_clue_id:
        added = game_session.add_clue(
            Clue(
                clue_id=choice.grants_clue_id,
                level_id=level_id,
                title=choice.grants_clue_title or "Suspect Testimony",
                description=choice.grants_clue_desc or node.text,
                is_critical=choice.is_critical_clue,
            )
        )
        if added:
            clue_granted = choice.grants_clue_title

    if choice.next_node_id is None:
        return jsonify({
            "closed": True,
            "clue_granted": clue_granted,
            "hud": serialize_hud(game_session),
        })

    next_node = suspect.get_node(choice.next_node_id)
    return jsonify({
        "closed": False,
        "clue_granted": clue_granted,
        "node": _serialize_node(suspect, next_node, game_session),
        "hud": serialize_hud(game_session),
    })


@game_bp.get("/journal")
def get_journal() -> Response:
    game_session = get_active_session(required=True)
    assert game_session is not None
    return jsonify({
        "hud": serialize_hud(game_session),
        "clues": [
            {
                "clue_id": c.clue_id,
                "level_id": c.level_id,
                "title": c.title,
                "description": c.description,
                "is_critical": c.is_critical,
            }
            for c in game_session.inventory.clues
        ],
        "items": [
            {
                "item_id": i.item_id,
                "level_id": i.level_id,
                "name": i.name,
                "description": i.description,
            }
            for i in game_session.inventory.items
        ],
        "decisions": dict(game_session.decisions),
    })


@game_bp.get("/ending")
def get_ending() -> Response:
    game_session = get_active_session(required=True)
    assert game_session is not None
    if not game_session.get_box(15).is_unlocked:
        raise APIError("Unlock the final Level 15 reliquary to reveal your ending.", 400)
    ending = game_session.evaluate_final_ending()
    return jsonify({
        "ending": {
            "ending_id": ending.ending_id,
            "title": ending.title,
            "tagline": ending.tagline,
            "summary": ending.summary,
            "verdict_note": ending.verdict_note,
        },
        "hud": serialize_hud(game_session),
    })
