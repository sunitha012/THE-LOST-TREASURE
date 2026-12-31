"""Independent player account API blueprint (Register / Login / Logout / Me).

Supports cross-device persistent accounts stored in PostgreSQL on Render
(or local SQLite during development). Uses Werkzeug PBKDF2 password hashing
and signed HTTP-only session cookies.
"""

from __future__ import annotations

import re
import uuid

from flask import Blueprint, Response, current_app, jsonify, session

from web.account_store import AccountStore
from web.session_helper import APIError, require_json_object

accounts_bp = Blueprint("accounts", __name__, url_prefix="/api/auth")

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,24}$")


def _store() -> AccountStore:
    return current_app.extensions["tlt_account_store"]


@accounts_bp.get("/me")
def get_me() -> Response:
    store = _store()
    acc_id = session.get("account_id")
    if isinstance(acc_id, str):
        info = store.get_account_by_id(acc_id)
        if info is not None:
            return jsonify({
                "authenticated": not info.is_guest,
                "backend": store.backend,
                "account": {
                    "account_id": info.account_id,
                    "username": info.username,
                    "is_guest": info.is_guest,
                },
            })
    return jsonify({
        "authenticated": False,
        "backend": store.backend,
        "account": None,
    })


@accounts_bp.post("/register")
def register() -> tuple[Response, int]:
    body = require_json_object()
    username = body.get("username", "")
    password = body.get("password", "")
    if not isinstance(username, str) or not _USERNAME_RE.match(username.strip()):
        raise APIError("Username must be 3–24 letters, numbers, or underscores.", 400)
    if not isinstance(password, str) or len(password) < 6 or len(password) > 128:
        raise APIError("Password must be between 6 and 128 characters.", 400)

    store = _store()
    if store.username_exists(username):
        raise APIError("That username is already registered. Try logging in instead.", 409)

    new_id = str(uuid.uuid4())
    info = store.create_account(new_id, username, password)
    session["account_id"] = info.account_id
    # Bind player token to account_id so isolated local DBs map 1-to-1 per account.
    session["player_token"] = info.account_id
    session.permanent = True
    return jsonify({
        "authenticated": True,
        "account": {
            "account_id": info.account_id,
            "username": info.username,
            "is_guest": False,
        },
    }), 201


@accounts_bp.post("/login")
def login() -> Response:
    body = require_json_object()
    username = body.get("username", "")
    password = body.get("password", "")
    if not isinstance(username, str) or not isinstance(password, str):
        raise APIError("Username and password are required.", 400)

    store = _store()
    info = store.verify_login(username, password)
    if info is None:
        raise APIError("Invalid username or password.", 401)

    session["account_id"] = info.account_id
    session["player_token"] = info.account_id
    session.permanent = True
    return jsonify({
        "authenticated": True,
        "account": {
            "account_id": info.account_id,
            "username": info.username,
            "is_guest": False,
        },
    })


@accounts_bp.post("/logout")
def logout() -> Response:
    session.pop("account_id", None)
    session.pop("active_slot", None)
    session.pop("player_token", None)
    return jsonify({"authenticated": False, "logged_out": True})
