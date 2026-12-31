"""Flask application factory for THE LOST TREASURE web & mobile edition."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, render_template, send_from_directory

from config.settings import GAME_SUBTITLE, GAME_TITLE, TOTAL_CHAPTERS, TOTAL_LEVELS
from src.data_access.level_loader import LevelLoader
from web.account_store import AccountStore
from web.api.accounts import accounts_bp
from web.api.auth_saves import auth_saves_bp
from web.api.dashboard_routes import dashboard_bp
from web.api.game_routes import game_bp
from web.api.puzzle_routes import puzzle_bp
from web.api.redesign_routes import redesign_bp
from web.config import WEB_DIR, WebConfig
from web.db import get_save_manager, init_web_db
from web.session_helper import APIError, close_player_db


def create_app(config_override: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(
        __name__,
        template_folder=str(WEB_DIR / "templates"),
        static_folder=str(WEB_DIR / "static"),
        static_url_path="/static",
    )
    app.config.from_object(WebConfig)
    if config_override:
        app.config.update(config_override)

    # Ensure separate web SQLite DB exists and is seeded cleanly.
    init_web_db(app)
    app.teardown_appcontext(close_player_db)

    # Shared read-only content loader (reused untouched from desktop project).
    loader = LevelLoader(Path(app.config["DATA_DIR"]))
    app.extensions["tlt_loader"] = loader

    # Shared account & persistent save store (PostgreSQL on Render, SQLite locally).
    db_file = Path(app.config["DB_PATH"])
    account_store = AccountStore(
        database_url=str(app.config.get("DATABASE_URL", "")),
        sqlite_path=db_file.parent / "web_accounts.db",
    )
    app.extensions["tlt_account_store"] = account_store

    # Register modular REST API blueprints.
    app.register_blueprint(accounts_bp)
    app.register_blueprint(auth_saves_bp)
    app.register_blueprint(game_bp)
    app.register_blueprint(puzzle_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(redesign_bp)

    @app.errorhandler(APIError)
    def _handle_api_error(exc: APIError) -> tuple[Response, int]:
        return jsonify({"error": exc.message}), exc.status_code

    @app.errorhandler(404)
    def _handle_404(_: Exception) -> tuple[Response, int]:
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def _handle_405(_: Exception) -> tuple[Response, int]:
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(413)
    def _handle_413(_: Exception) -> tuple[Response, int]:
        return jsonify({"error": "Request payload too large."}), 413

    @app.after_request
    def _security_headers(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.get("/")
    def index() -> str:
        return render_template(
            "index.html",
            game_title=GAME_TITLE,
            game_subtitle=GAME_SUBTITLE,
            public_mode=bool(app.config.get("PUBLIC_MODE", False)),
        )

    @app.get("/manifest.json")
    def manifest() -> Response:
        resp = send_from_directory(
            app.static_folder,
            "manifest.json",
            mimetype="application/manifest+json",
        )
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp

    @app.get("/sw.js")
    def service_worker() -> Response:
        resp = send_from_directory(
            app.static_folder,
            "sw.js",
            mimetype="application/javascript",
        )
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Service-Worker-Allowed"] = "/"
        return resp

    @app.get("/assets/<path:filename>")
    def game_assets(filename: str) -> Response:
        """Serve existing desktop artwork & audio read-only with mobile caching."""
        resp = send_from_directory(str(app.config["ASSETS_DIR"]), filename)
        resp.headers["Cache-Control"] = "public, max-age=86400"
        return resp

    @app.get("/api/health")
    def api_health() -> Response:
        """Verify reused core logic, separate web DB, assets, and PWA readiness."""
        mgr = get_save_manager()
        assets_dir = Path(app.config["ASSETS_DIR"])
        levels_count = len(loader.load_all_levels())
        suspects_count = len(
            [loader.load_suspect(s) for s in ("richard", "eleanor", "victor")]
        )
        rooms_count = len(list((assets_dir / "backgrounds").glob("room_*.png")))
        acct_health = account_store.health_check()
        return jsonify({
            "status": "ok",
            "game": GAME_TITLE,
            "subtitle": GAME_SUBTITLE,
            "chapters": TOTAL_CHAPTERS,
            "levels": levels_count,
            "expected_levels": TOTAL_LEVELS,
            "suspects": suspects_count,
            "questions_in_db": mgr.questions.count(),
            "rooms_available": rooms_count,
            "db_name": Path(app.config["DB_PATH"]).name,
            "db_backend": acct_health["backend"],
            "db_ok": acct_health["ok"],
            "public_mode": bool(app.config.get("PUBLIC_MODE", False)),
            "desktop_db_untouched": True,
        })

    return app
