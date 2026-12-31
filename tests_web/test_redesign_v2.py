"""End-to-end automated tests for the redesigned v2 point-and-click mystery game."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from web.app import create_app
from web.session_helper import CODE_RATE_LIMITER

ROOMS_JSON = Path(__file__).resolve().parent.parent / "web" / "redesign_data" / "rooms.json"


@pytest.fixture()
def v2_app(tmp_path: Path):
    CODE_RATE_LIMITER._hits.clear()
    return create_app({
        "TESTING": True,
        "DB_PATH": tmp_path / "v2_test.db",
        "SECRET_KEY": "test-secret-v2",
    })


def test_all_15_rooms_have_5_subjects_unique_passwords_and_safe() -> None:
    rooms = json.loads(ROOMS_JSON.read_text(encoding="utf-8"))
    assert len(rooms) == 15
    seen_pw: set[str] = set()
    for r in rooms:
        pw = r["password"]
        assert len(pw) == 5 and pw.isalpha() and pw.isupper()
        assert pw not in seen_pw
        seen_pw.add(pw)

        subjects = {q["subject"] for q in r["questions"]}
        assert subjects == {
            "Python & Programming",
            "Logical Reasoning & Aptitude",
            "English Grammar & Vocabulary",
            "Mathematics",
            "Computer Science & GK",
        }
        assert any(o["kind"] == "safe" for o in r["objects"])
        assert sum(1 for o in r["objects"] if o["kind"] == "question") == 5
        assert len(r["objects"]) >= 7


def test_level1_any_order_letters_no_autounlock_and_manual_safe(v2_app) -> None:
    c = v2_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Kiran", "mode": "learning", "slot_number": 1})

    room = c.get("/api/v2/rooms/1").get_json()["room"]
    assert room["title"] == "Grand Entrance Study"
    assert len(room["objects"]) == 12
    assert room["safe_unlocked"] is False
    assert room["letters_collected"] == 0

    # Question modal must NEVER leak letter or answer before solving
    q_open = c.post("/api/v2/rooms/1/interact", json={"object_id": "m1_bookshelf"}).get_json()
    assert q_open["action"] == "open_question"
    assert "letter" not in q_open["question"]
    assert "answer" not in q_open["question"]

    # Solve all 5 questions in REVERSE / arbitrary order!
    answers = [(4, "Stack"), (2, "Secretive"), (0, "11"), (3, "30"), (1, "30")]
    for qi, ans in answers:
        sr = c.post(f"/api/v2/rooms/1/question/{qi}/submit", json={"answer": ans}).get_json()
        assert sr["is_correct"] is True
        assert sr["letter"] == "CRYPT"[qi]

    # CRITICAL: Even after ALL 5 questions solved, Level 1 safe MUST stay locked!
    after_5 = c.get("/api/v2/rooms/1").get_json()["room"]
    assert after_5["letters_collected"] == 5
    assert after_5["safe_unlocked"] is False
    assert c.get("/api/v2/rooms/2").status_code == 403

    # Letters are saved inside the player's Inventory!
    journal = c.get("/api/journal").get_json()
    item_names = [i["name"] for i in journal["items"]]
    assert sum("Cipher Letter" in n for n in item_names) == 5

    # Wrong password produces immersive error WITHOUT revealing 'CRYPT'
    wrong = c.post("/api/v2/rooms/1/unlock-safe", json={"password": "WRONG"}).get_json()
    assert wrong["unlocked"] is False
    assert "CRYPT" not in wrong["message"].upper()

    # Correct manual 5-letter password unlocks the safe AND Level 2!
    ok = c.post("/api/v2/rooms/1/unlock-safe", json={"password": "crypt"}).get_json()
    assert ok["unlocked"] is True and ok["bonus_points"] == 250
    assert ok["next_level_id"] == 2
    assert c.get("/api/v2/rooms/2").status_code == 200


def test_v2_python_sandbox_and_all_15_passwords_end_to_end(v2_app) -> None:
    c = v2_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Hero", "mode": "learning", "slot_number": 1})
    rooms = json.loads(ROOMS_JSON.read_text(encoding="utf-8"))

    # Unlock Level 1 first
    for qi in range(5):
        c.post(f"/api/v2/rooms/1/question/{qi}/skip", json={})
    assert c.post("/api/v2/rooms/1/unlock-safe", json={"password": "CRYPT"}).get_json()["unlocked"]

    # Test real Python code_write sandbox on Level 2 Q0
    bad = c.post("/api/v2/rooms/2/question/0/submit", json={"answer": "import os"}).get_json()
    assert bad["is_correct"] is False
    good = c.post(
        "/api/v2/rooms/2/question/0/submit",
        json={"answer": "def double_num(n):\n    return n * 2\n"},
    ).get_json()
    assert good["is_correct"] is True and good["letter"] == "D"

    # Unlock through Level 15 using each room's unique 5-letter password
    for r in rooms[1:]:
        lid = r["level_id"]
        assert c.get(f"/api/v2/rooms/{lid}").status_code == 200
        pw_res = c.post(f"/api/v2/rooms/{lid}/unlock-safe", json={"password": r["password"]})
        assert pw_res.get_json()["unlocked"] is True

    # Accuse Richard Vance and verify ending computes cleanly
    c.post("/api/v2/rooms/15/interact", json={"object_id": "m15_acc_richard"})
    end = c.get("/api/v2/ending").get_json()["ending"]
    assert end["ending_id"] in ("master_detective", "truth_seeker", "treasure_hunter")


def test_v2_challenge_mode_skip_rules(v2_app) -> None:
    c = v2_app.test_client()
    c.post("/api/saves/new", json={"player_name": "Pro", "mode": "challenge", "slot_number": 1})

    # Cannot skip before 1 real attempt
    assert c.post("/api/v2/rooms/1/question/0/skip", json={}).status_code == 400
    assert c.post("/api/v2/rooms/1/question/0/submit", json={"answer": "999"}).status_code == 200
    assert c.post("/api/v2/rooms/1/question/0/skip", json={}).status_code == 200
    # Second skip in same room blocked
    c.post("/api/v2/rooms/1/question/1/submit", json={"answer": "999"})
    assert c.post("/api/v2/rooms/1/question/1/skip", json={}).status_code == 400
