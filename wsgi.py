"""Production WSGI entry point for Gunicorn / Render / Waitress."""

from __future__ import annotations

import os
from pathlib import Path

from web.app import create_app

_config_override: dict[str, object] = {}
_data_root = os.environ.get("TLT_DATA_VOLUME")
if _data_root:
    _config_override["DB_PATH"] = Path(_data_root) / "web_treasure.db"

app = create_app(_config_override)
