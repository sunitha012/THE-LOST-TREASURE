"""Safe isolated execution for player-submitted Python and SQL challenges.

Security layers for Python code:
1. Static AST allow-list check (blocks imports, dunders, dangerous builtins).
2. Isolated child subprocess (`shell=False`) in a temporary empty directory
   with minimal environment variables.
3. Stripped `__builtins__` inside `code_worker.py`.
4. Hard wall-clock timeout and output byte limit.

Security for SQL challenges:
- Executes against a brand-new in-memory SQLite database (`:memory:`) seeded
  only with the puzzle's sample table, with `PRAGMA query_only = ON` enabled
  before running the player's SELECT statement.
"""

from __future__ import annotations

import ast
import json
import sqlite3
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from config.settings import CODE_EXEC_MAX_OUTPUT_BYTES, CODE_EXEC_TIMEOUT_SEC

_WORKER_PATH = Path(__file__).resolve().parent / "code_worker.py"

_FORBIDDEN_CALLS = frozenset({
    "eval", "exec", "compile", "__import__", "open", "input", "breakpoint",
    "getattr", "setattr", "delattr", "globals", "locals", "vars", "dir",
    "memoryview", "help", "exit", "quit",
})

_MAX_AST_NODES = 250


@dataclass(frozen=True)
class ExecutionResult:
    """Structured result returned by Python or SQL challenge execution."""

    ok: bool
    passed: bool
    error: str | None = None
    stdout: str = ""
    details: list[dict[str, Any]] = field(default_factory=list)


def validate_python_ast(code: str) -> str | None:
    """Return an error message if `code` violates static safety rules, else None."""
    if len(code.strip()) == 0:
        return "Code cannot be empty."
    if len(code) > 4000:
        return "Code exceeds the 4,000 character safety limit."

    try:
        tree = ast.parse(code, filename="<player_code>", mode="exec")
    except SyntaxError as exc:
        return f"SyntaxError on line {exc.lineno}: {exc.msg}"

    node_count = 0
    for node in ast.walk(tree):
        node_count += 1
        if node_count > _MAX_AST_NODES:
            return "Code is too complex (exceeds AST node safety limit)."
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return "Imports are disabled in puzzle challenges."
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return f"Access to private/dunder attribute '{node.attr}' is blocked."
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            return f"Access to dunder name '{node.id}' is blocked."
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _FORBIDDEN_CALLS:
                return f"Function '{node.func.id}()' is blocked in puzzle challenges."
        if isinstance(node, (ast.Global, ast.Nonlocal, ast.Delete)):
            return "Statement type is not allowed in puzzle challenges."

    return None


class SafeCodeRunner:
    """Runs player Python code in an isolated subprocess and SQL in `:memory:`."""

    def __init__(self, timeout_sec: float = CODE_EXEC_TIMEOUT_SEC) -> None:
        self._timeout_sec = max(0.5, min(5.0, float(timeout_sec)))

    def run_python(self, code: str, test_cases: list[dict[str, Any]]) -> ExecutionResult:
        """Validate AST and execute `code` against `test_cases` in a child process."""
        safety_error = validate_python_ast(code)
        if safety_error is not None:
            return ExecutionResult(ok=False, passed=False, error=safety_error)

        request_json = json.dumps({"code": code, "test_cases": test_cases})
        minimal_env = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}

        with tempfile.TemporaryDirectory(prefix="tlt_sandbox_") as temp_dir:
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(_WORKER_PATH)],
                    input=request_json,
                    text=True,
                    capture_output=True,
                    cwd=temp_dir,
                    env=minimal_env,
                    timeout=self._timeout_sec,
                    shell=False,
                    check=False,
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

    def run_sql(
        self,
        query: str,
        schema_sql: str,
        expected_rows: list[list[Any]],
    ) -> ExecutionResult:
        """Run a player SELECT query inside a fresh read-only in-memory SQLite DB."""
        cleaned = query.strip().rstrip(";").strip()
        if not cleaned:
            return ExecutionResult(ok=False, passed=False, error="SQL query cannot be empty.")
        if ";" in cleaned:
            return ExecutionResult(
                ok=False,
                passed=False,
                error="Only a single SELECT statement is allowed.",
            )
        if not cleaned.upper().startswith("SELECT"):
            return ExecutionResult(
                ok=False,
                passed=False,
                error="Query must start with SELECT.",
            )

        conn = sqlite3.connect(":memory:")
        try:
            conn.executescript(schema_sql)
            conn.execute("PRAGMA query_only = ON;")
            rows = [list(r) for r in conn.execute(cleaned).fetchall()]
        except sqlite3.Error as exc:
            return ExecutionResult(ok=False, passed=False, error=f"SQL Error: {exc}")
        finally:
            conn.close()

        matched = rows == expected_rows
        return ExecutionResult(
            ok=True,
            passed=matched,
            error=None if matched else f"Got {rows}, expected {expected_rows}.",
            details=[{"expected": expected_rows, "actual": rows, "passed": matched}],
        )
