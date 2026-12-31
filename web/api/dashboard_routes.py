"""REST API blueprint for Player Dashboard analytics, achievements, and Review Later."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify

from web.session_helper import (
    get_active_session,
    get_loader,
    get_player_save_manager,
    serialize_hud,
)

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.get("/dashboard")
def get_dashboard() -> Response:
    game_session = get_active_session(required=False)
    ach_defs = get_loader().load_achievements()
    if game_session is None:
        return jsonify({
            "has_game": False,
            "hud": None,
            "categories": [],
            "achievements": [
                {
                    "id": str(a["id"]),
                    "title": str(a["title"]),
                    "description": str(a["description"]),
                    "unlocked": False,
                }
                for a in ach_defs
            ],
            "review_later": [],
        })

    mgr = get_player_save_manager()
    cat_rows = mgr.saves.get_category_stats(game_session.save_id)
    skipped_rows = mgr.saves.get_skipped_questions(game_session.save_id)

    categories = []
    for r in cat_rows:
        total = int(r["total"] or 0)
        correct = int(r["correct"] or 0)
        categories.append({
            "category": str(r["category"]),
            "correct": correct,
            "total": total,
            "skipped": int(r["skipped"] or 0),
            "accuracy_pct": int((correct / total) * 100) if total > 0 else 0,
            "points": int(r["points"] or 0),
        })

    achievements = [
        {
            "id": str(a["id"]),
            "title": str(a["title"]),
            "description": str(a["description"]),
            "unlocked": str(a["id"]) in game_session.achievements,
        }
        for a in ach_defs
    ]

    review_later = [
        {
            "question_id": str(r["id"]),
            "level_id": int(r["level_id"]),
            "category": str(r["category"]),
            "prompt": str(r["prompt"]),
            "explanation": str(r["explanation"]),
        }
        for r in skipped_rows
    ]

    return jsonify({
        "has_game": True,
        "hud": serialize_hud(game_session),
        "categories": categories,
        "achievements": achievements,
        "review_later": review_later,
    })
