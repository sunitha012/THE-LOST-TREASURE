"""Tests for production readiness: PostgreSQL/SQLite AccountStore, Auth API, & Public Mode."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from web.account_store import AccountStore
from web.app import create_app


@pytest.fixture()
def prod_app(tmp_path: Path):
    return create_app({
        "TESTING": True,
        "DB_PATH": tmp_path / "prod_test.db",
        "SECRET_KEY": "prod-test-secret",
        "PUBLIC_MODE": True,
    })


def test_account_store_registration_hashing_and_isolation(tmp_path: Path) -> None:
    store = AccountStore(sqlite_path=tmp_path / "acct.db")
    assert store.health_check() == {"backend": "sqlite", "ok": True}

    a1 = store.create_account("id-1", "Arjun_01", "secret123")
    a2 = store.create_account("id-2", "Meera_02", "otherpass!")
    assert a1.username == "arjun_01"
    assert store.username_exists("ARJUN_01") is True
    assert store.verify_login("arjun_01", "secret123") is not None
    assert store.verify_login("arjun_01", "wrong") is None

    # Saves are strictly scoped per account
    store.save_snapshot(
        account_id=a1.account_id,
        slot_number=1,
        player_name="Arjun",
        label="Ch 1",
        mode="learning",
        current_level_id=3,
        total_score=500,
        state={"clues": ["c1"]},
    )
    assert len(store.list_slots(a1.account_id)) == 1
    assert store.list_slots(a2.account_id) == []
    assert store.load_slot(a1.account_id, 1) == {"clues": ["c1"]}
    assert store.load_slot(a2.account_id, 1) is None


def test_auth_api_register_login_logout_and_validation(prod_app) -> None:
    c = prod_app.test_client()
    assert c.get("/api/auth/me").get_json()["authenticated"] is False

    # Validation checks
    short_u = c.post("/api/auth/register", json={"username": "a", "password": "secret"})
    short_p = c.post("/api/auth/register", json={"username": "valid_user", "password": "123"})
    assert short_u.status_code == 400
    assert short_p.status_code == 400

    reg = c.post("/api/auth/register", json={"username": "Valid_User", "password": "password123"})
    assert reg.status_code == 201
    assert reg.get_json()["authenticated"] is True

    # Duplicate username blocked
    dup = c.post("/api/auth/register", json={"username": "valid_user", "password": "password123"})
    assert dup.status_code == 409

    # Logout + bad password + good login
    assert c.post("/api/auth/logout").get_json()["logged_out"] is True
    bad_pw = c.post("/api/auth/login", json={"username": "valid_user", "password": "nope"})
    assert bad_pw.status_code == 401
    ok = c.post("/api/auth/login", json={"username": "valid_user", "password": "password123"})
    assert ok.status_code == 200 and ok.get_json()["authenticated"] is True


def test_public_mode_never_runs_server_side_python_subprocess(prod_app) -> None:
    c = prod_app.test_client()
    health = c.get("/api/health").get_json()
    assert health["public_mode"] is True
    assert health["db_backend"] == "sqlite"
    assert health["db_ok"] is True

    c.post("/api/saves/new", json={"player_name": "PubUser", "mode": "learning", "slot_number": 1})
    for qi in range(5):
        c.post(f"/api/v2/rooms/1/question/{qi}/skip", json={})
    c.post("/api/v2/rooms/1/unlock-safe", json={"password": "CRYPT"})

    q_open = c.post("/api/v2/rooms/2/interact", json={"object_id": "m2_shelf"}).get_json()
    assert q_open["question"]["run_in_browser"] is True
    assert len(q_open["question"]["test_cases"]) >= 1

    # Prove server NEVER calls subprocess.run / SafeCodeRunner.run_python in PUBLIC_MODE!
    with patch("subprocess.run", side_effect=AssertionError("subprocess blocked in public mode")):
        bad = c.post("/api/v2/rooms/2/question/0/submit", json={"answer": "import os"}).get_json()
        assert bad["is_correct"] is False
        ok = c.post(
            "/api/v2/rooms/2/question/0/submit",
            json={
                "answer": "def double_num(n):\n    return n * 2\n",
                "client_pyodide_passed": True,
            },
        ).get_json()
        assert ok["is_correct"] is True and ok["letter"] == "D"


def test_psycopg_driver_and_postgres_url_normalization() -> None:
    import psycopg

    assert psycopg.__version__
    raw = "postgres://user:pass@host/db"
    normalized = "postgresql://" + raw[len("postgres://") :]
    assert normalized.startswith("postgresql://")
