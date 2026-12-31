"""Comprehensive tests for Step 2 REST APIs, player isolation, and code-exec security."""

from __future__ import annotations

from pathlib import Path

import pytest

from web.app import create_app
from web.session_helper import CODE_RATE_LIMITER


@pytest.fixture()
def web_app(tmp_path: Path):
    CODE_RATE_LIMITER._hits.clear()
    return create_app({
        "TESTING": True,
        "DB_PATH": tmp_path / "web_api_test.db",
        "SECRET_KEY": "test-secret-key-for-unit-tests",
    })


def test_multi_browser_player_isolation(web_app) -> None:
    """Two separate devices both using Slot 1 must NEVER see or overwrite each other."""
    phone_a = web_app.test_client()
    phone_b = web_app.test_client()

    r1 = phone_a.post(
        "/api/saves/new",
        json={"player_name": "Arjun", "mode": "learning", "slot_number": 1},
    )
    assert r1.status_code == 201
    r2 = phone_b.post(
        "/api/saves/new",
        json={"player_name": "Meera", "mode": "challenge", "slot_number": 1},
    )
    assert r2.status_code == 201

    click = phone_a.post("/api/levels/1/hotspot", json={"hotspot_id": "l1_letter"})
    assert click.status_code == 200
    assert click.get_json()["points_awarded"] == 25

    sess_a = phone_a.get("/api/session").get_json()["active_game"]
    sess_b = phone_b.get("/api/session").get_json()["active_game"]
    assert sess_a["player_name"] == "Arjun" and sess_a["clues_count"] == 1
    assert sess_b["player_name"] == "Meera" and sess_b["clues_count"] == 0

    phone_a.delete("/api/saves/1")
    assert phone_a.get("/api/saves").get_json()["slots"] == []
    b_slots = phone_b.get("/api/saves").get_json()["slots"]
    assert len(b_slots) == 1 and b_slots[0]["player_name"] == "Meera"


def test_input_validation_and_anti_cheat_guards(web_app) -> None:
    c = web_app.test_client()
    bad_name = c.post("/api/saves/new", json={"player_name": "../../bad", "slot_number": 1})
    bad_slot = c.post("/api/saves/new", json={"player_name": "Ana", "slot_number": 9})
    bad_mode = c.post("/api/saves/new", json={"player_name": "Ana", "mode": "godmode"})
    assert bad_name.status_code == 400
    assert bad_slot.status_code == 400
    assert bad_mode.status_code == 400

    c.post("/api/saves/new", json={"player_name": "Ana", "mode": "learning", "slot_number": 1})

    # Cannot jump to locked Level 2 or read premature ending
    assert c.get("/api/levels/2").status_code == 403
    assert c.get("/api/levels/2/puzzle").status_code == 403
    assert c.get("/api/ending").status_code == 400

    # Cannot force clue-gated Richard confrontation option without the forged ledger clue
    d_resp = c.get("/api/suspects/richard").get_json()["node"]
    assert d_resp["choices"][2]["unlocked"] is False
    cheat = c.post(
        "/api/suspects/richard/choose",
        json={"node_id": "start", "choice_index": 2, "level_id": 7},
    )
    assert cheat.status_code == 403

    # Puzzle GET must NEVER leak answers or explanations while digits are locked
    puzzle = c.get("/api/levels/1/puzzle").get_json()["puzzle"]
    for q in puzzle["questions"]:
        assert "answer" not in q
        assert "explanation" not in q


def test_full_level1_unlock_percentage_hotspots_and_dashboard(web_app) -> None:
    c = web_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Priya", "mode": "learning", "slot_number": 1})

    room = c.get("/api/levels/1").get_json()["level"]
    assert room["background_url"] == "/assets/backgrounds/room_01.png"
    first_bounds = room["hotspots"][0]["bounds_pct"]
    assert 0 <= first_bounds["left"] <= 100 and 0 <= first_bounds["top"] <= 100

    first = c.post("/api/levels/1/hotspot", json={"hotspot_id": "l1_letter"}).get_json()
    dupe = c.post("/api/levels/1/hotspot", json={"hotspot_id": "l1_letter"}).get_json()
    assert first["points_awarded"] == 25
    assert dupe["points_awarded"] == 0

    q0 = c.post("/api/levels/1/puzzle/0/submit", json={"answer": "1998"}).get_json()
    assert q0["is_correct"] is True
    skip_r = c.post("/api/levels/1/puzzle/1/skip", json={}).get_json()
    assert skip_r["skipped"] is True and skip_r["points_awarded"] == 0
    assert skip_r["answer"] == "30"
    q2 = c.post("/api/levels/1/puzzle/2/submit", json={"answer": "13"}).get_json()
    q3 = c.post("/api/levels/1/puzzle/3/submit", json={"answer": "Secretive"}).get_json()
    assert q2["is_correct"] is True and q3["is_correct"] is True
    final_q = c.post("/api/levels/1/puzzle/4/submit", json={"answer": "Stack"}).get_json()
    assert final_q["is_correct"] is True and final_q["level_completed"] is True
    assert final_q["next_level_id"] == 2

    assert c.get("/api/levels/2").status_code == 200

    dash = c.get("/api/dashboard").get_json()
    assert dash["has_game"] is True
    assert len(dash["review_later"]) == 1
    assert any(a["id"] == "first_box" and a["unlocked"] for a in dash["achievements"])


def test_python_and_sql_sandbox_protection_and_rate_limit(web_app) -> None:
    c = web_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Dev", "mode": "learning", "slot_number": 1})

    for slot_i in range(5):
        c.post(f"/api/levels/1/puzzle/{slot_i}/skip", json={})

    bad_imp = c.post(
        "/api/levels/2/puzzle/2/submit",
        json={"answer": "import os\nos.listdir('.')"},
    ).get_json()
    assert bad_imp["is_correct"] is False
    assert "disabled" in bad_imp["feedback"].lower()

    loop_r = c.post(
        "/api/levels/2/puzzle/2/submit",
        json={"answer": "def double_num(n):\n    while True: pass"},
    ).get_json()
    assert loop_r["is_correct"] is False
    assert "timed out" in loop_r["feedback"].lower()

    oversize = c.post("/api/levels/2/puzzle/2/submit", json={"answer": "x = 1\n" * 1000})
    assert oversize.status_code == 400

    good_py = c.post(
        "/api/levels/2/puzzle/2/submit",
        json={"answer": "def double_num(n):\n    return n * 2\n"},
    ).get_json()
    assert good_py["is_correct"] is True

    # Unlock Levels 3 and 4 to test SQL runner directly
    for lid in (2, 3):
        for slot_i in range(5):
            c.post(f"/api/levels/{lid}/puzzle/{slot_i}/skip", json={})

    bad_sql = c.post(
        "/api/levels/4/puzzle/3/submit",
        json={"answer": "DROP TABLE clues"},
    ).get_json()
    assert bad_sql["is_correct"] is False
    ok_sql = c.post(
        "/api/levels/4/puzzle/3/submit",
        json={"answer": "SELECT title FROM clues WHERE is_critical = 1 ORDER BY title ASC"},
    ).get_json()
    assert ok_sql["is_correct"] is True

    CODE_RATE_LIMITER._hits.clear()
    for _ in range(15):
        assert CODE_RATE_LIMITER.allow("player-x") is True
    assert CODE_RATE_LIMITER.allow("player-x") is False


def test_challenge_mode_skip_and_hint_limits_and_settings(web_app) -> None:
    c = web_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Pro", "mode": "challenge", "slot_number": 1})

    # Cannot skip before 1 real attempt
    assert c.post("/api/levels/1/puzzle/0/skip", json={}).status_code == 400
    w = c.post("/api/levels/1/puzzle/0/submit", json={"answer": "2026"}).get_json()
    assert w["is_correct"] is False
    assert c.post("/api/levels/1/puzzle/0/skip", json={}).status_code == 200
    # Second skip in same level blocked in Challenge Mode
    c.post("/api/levels/1/puzzle/1/submit", json={"answer": "999"})
    assert c.post("/api/levels/1/puzzle/1/skip", json={}).status_code == 400

    # Max 2 hints per level
    assert c.post("/api/levels/1/puzzle/1/hint", json={}).status_code == 200
    assert c.post("/api/levels/1/puzzle/2/hint", json={}).status_code == 200
    assert c.post("/api/levels/1/puzzle/3/hint", json={}).status_code == 400

    # Settings validation & round-trip
    assert c.put("/api/settings", json={"music_volume": "loud"}).status_code == 400
    put = c.put(
        "/api/settings",
        json={"music_volume": 0.4, "muted": True, "default_mode": "challenge"},
    )
    assert put.status_code == 200 and put.get_json()["muted"] is True
