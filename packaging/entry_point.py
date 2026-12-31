"""PyInstaller entry point for THE LOST TREASURE (keeps existing source untouched).

Responsibilities when packaged as a Windows executable:
1. If launched with `--tlt-code-worker`, execute the isolated Python puzzle
   worker and exit immediately without opening a Pygame window.
2. Patch `SafeCodeRunner.run_python` in memory when `sys.frozen` is True so
   Python code challenges spawn `[sys.executable, "--tlt-code-worker"]`
   instead of trying to run `code_worker.py` with the game exe directly.
3. If launched with `--tlt-smoke-test`, run a headless self-check inside the
   real frozen executable (assets, data, SQLite, frozen code worker, SDL).
4. Otherwise, launch the normal game via `main.main()`.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from typing import Any


def _frozen_run_python(
    self: Any,
    code: str,
    test_cases: list[dict[str, Any]],
) -> Any:
    from config.settings import CODE_EXEC_MAX_OUTPUT_BYTES
    from src.services.code_runner import ExecutionResult, validate_python_ast

    safety_error = validate_python_ast(code)
    if safety_error is not None:
        return ExecutionResult(ok=False, passed=False, error=safety_error)

    request_json = json.dumps({"code": code, "test_cases": test_cases})
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    with tempfile.TemporaryDirectory(prefix="tlt_sandbox_") as temp_dir:
        try:
            proc = subprocess.run(
                [sys.executable, "--tlt-code-worker"],
                input=request_json,
                text=True,
                capture_output=True,
                cwd=temp_dir,
                timeout=self._timeout_sec,
                shell=False,
                check=False,
                creationflags=creation_flags,
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                ok=False,
                passed=False,
                error=f"Execution timed out after {self._timeout_sec:.1f}s (possible loop).",
            )
        except OSError as exc:
            return ExecutionResult(
                ok=False,
                passed=False,
                error=f"Sandbox process could not start: {exc}",
            )

    output = (proc.stdout or "")[:CODE_EXEC_MAX_OUTPUT_BYTES].strip()
    if not output:
        stderr_msg = (proc.stderr or "No output returned.").strip()[:400]
        return ExecutionResult(ok=False, passed=False, error=stderr_msg)

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return ExecutionResult(ok=False, passed=False, error="Malformed sandbox response.")

    return ExecutionResult(
        ok=bool(data.get("ok")),
        passed=bool(data.get("passed")),
        error=data.get("error"),
        stdout=str(data.get("stdout", "")),
        details=list(data.get("details", [])),
    )


def _install_frozen_worker_patch() -> None:
    if getattr(sys, "frozen", False):
        from src.services.code_runner import SafeCodeRunner

        SafeCodeRunner.run_python = _frozen_run_python  # type: ignore[method-assign]


def _run_smoke_test() -> int:
    """Verify the packaged executable's assets, DB, worker, SQL, and rendering."""
    import os
    from pathlib import Path

    report: dict[str, Any] = {}
    _install_frozen_worker_patch()

    from config.settings import ASSETS_DIR, DATA_DIR, DB_PATH, TOTAL_LEVELS, GameMode
    from src.core.game import Game
    from src.data_access.level_loader import LevelLoader
    from src.services.code_runner import SafeCodeRunner
    from src.services.game_session import GameSession

    # 1. Verify bundled read-only data & assets exist
    report["frozen"] = bool(getattr(sys, "frozen", False))
    report["assets_dir_exists"] = ASSETS_DIR.exists()
    report["data_dir_exists"] = DATA_DIR.exists()
    report["rooms_count"] = len(list((ASSETS_DIR / "backgrounds").glob("room_*.png")))
    report["portraits_count"] = len(list((ASSETS_DIR / "characters").glob("*.png")))
    report["sfx_count"] = len(list((ASSETS_DIR / "audio" / "sfx").glob("*.wav")))
    report["music_count"] = len(list((ASSETS_DIR / "audio" / "music").glob("*.wav")))
    report["db_path"] = str(DB_PATH)

    # 2. Verify all 15 levels and 3 suspects load
    loader = LevelLoader()
    levels = loader.load_all_levels()
    report["levels_loaded"] = len(levels)
    report["suspects_loaded"] = len([loader.load_suspect(s) for s in ("richard", "eleanor", "victor")])

    # 3. Verify frozen isolated Python code worker subprocess (no second window!)
    runner = SafeCodeRunner(timeout_sec=2.0)
    py_ok = runner.run_python(
        "def double_num(n):\n    return n * 2\n",
        [{"call": "double_num(6)", "expected": 12}],
    )
    py_block = runner.run_python("import os\n", [])
    report["worker_python_ok"] = py_ok.passed
    report["worker_blocks_import"] = not py_block.passed and py_block.error is not None

    # 4. Verify in-memory SQL runner
    sql_ok = runner.run_sql(
        "SELECT title FROM clues WHERE id = 1",
        "CREATE TABLE clues (id INT, title TEXT); INSERT INTO clues VALUES (1, 'Seal');",
        [["Seal"]],
    )
    report["sql_runner_ok"] = sql_ok.passed

    # 5. Verify Game boot, DB seeding, save/load round-trip (using temp DB so dist DB stays clean!)
    with tempfile.TemporaryDirectory(prefix="tlt_exe_test_") as tmp_dir:
        tmp_db = Path(tmp_dir) / "smoke.db"
        g = Game(enable_audio=False, db_path=tmp_db)
        report["questions_seeded"] = g.save_manager.questions.count()
        state = g.save_manager.create_new_game("SmokeTester", GameMode.LEARNING, slot_number=1)
        sess = GameSession(g.save_manager, g.loader, state)
        sess.save()
        reloaded = g.save_manager.load_slot(1)
        report["save_load_ok"] = reloaded is not None and reloaded["slot"]["player_name"] == "SmokeTester"
        g._update(0.05)
        g._render()
        report["window_size"] = list(g._window.get_size())
        g.shutdown()

    # 6. Verify real default DB path is writable and seeded cleanly (without adding player saves)
    from src.data_access.database import Database
    from src.data_access.save_manager import SaveManager

    db = Database(DB_PATH)
    sm = SaveManager(db)
    report["dist_db_exists"] = DB_PATH.exists()
    report["dist_db_questions"] = sm.questions.count()
    report["dist_db_saves"] = len(sm.list_slot_summaries())
    db.close()

    # Optional result file (useful because Windows GUI exe has no console)
    out_file = os.environ.get("TLT_SMOKE_OUT")
    text = json.dumps(report, indent=2)
    if out_file:
        Path(out_file).write_text(text, encoding="utf-8")

    ok = (
        report["assets_dir_exists"]
        and report["rooms_count"] == 15
        and report["portraits_count"] == 3
        and report["sfx_count"] >= 6
        and report["music_count"] >= 1
        and report["levels_loaded"] == TOTAL_LEVELS
        and report["suspects_loaded"] == 3
        and report["worker_python_ok"]
        and report["worker_blocks_import"]
        and report["sql_runner_ok"]
        and report["questions_seeded"] == 75
        and report["save_load_ok"]
        and report["dist_db_exists"]
        and report["dist_db_questions"] == 75
    )
    return 0 if ok else 1


def entry() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "--tlt-code-worker":
        from src.services.code_worker import main as worker_main

        worker_main()
        return 0

    if len(sys.argv) >= 2 and sys.argv[1] == "--tlt-smoke-test":
        return _run_smoke_test()

    _install_frozen_worker_patch()
    from main import main as game_main

    return game_main()


if __name__ == "__main__":
    raise SystemExit(entry())
