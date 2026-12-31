"""Automated tests verifying the Step 1 Flask web skeleton and PWA endpoints."""

from __future__ import annotations

from pathlib import Path

import pytest

from web.app import create_app


@pytest.fixture()
def client(tmp_path: Path):
    app = create_app({
        "TESTING": True,
        "DB_PATH": tmp_path / "web_test.db",
    })
    with app.test_client() as c:
        yield c


def test_index_renders_pwa_shell(client) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "THE LOST TREASURE" in html
    assert 'rel="manifest"' in html
    assert "/static/js/main.js" in html
    main_js = client.get("/static/js/main.js").get_data(as_text=True)
    assert "sw.js" in main_js


def test_health_endpoint_reuses_core_and_seeds_separate_db(client) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["levels"] == 15
    assert data["suspects"] == 3
    assert data["questions_in_db"] == 75
    assert data["rooms_available"] == 15
    assert data["db_name"] == "web_test.db"
    assert data["desktop_db_untouched"] is True


def test_assets_and_pwa_files_served(client) -> None:
    assert client.get("/manifest.json").status_code == 200
    assert client.get("/sw.js").status_code == 200
    assert client.get("/static/icons/icon-192.png").status_code == 200
    assert client.get("/static/icons/icon-512.png").status_code == 200
    room = client.get("/assets/backgrounds/room_01.png")
    assert room.status_code == 200
    assert room.mimetype == "image/png"
    room.close()
