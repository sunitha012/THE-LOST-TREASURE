"""Minimal isolated worker script executed in a child Python process.

Reads a JSON payload from stdin:
    {"code": "...", "test_cases": [{"call": "fn(1)", "expected": 2}]}
Executes inside a strictly allow-listed builtins dict and prints JSON result.
"""

from __future__ import annotations

import builtins
import io
import json
import sys
from contextlib import redirect_stdout
from typing import Any

MAX_OUTPUT_CHARS = 4096

SAFE_BUILTIN_NAMES = (
    "abs", "all", "any", "bool", "dict", "enumerate", "float", "int",
    "isinstance", "len", "list", "max", "min", "pow", "print", "range",
    "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip",
)


def _safe_builtins() -> dict[str, Any]:
    return {name: getattr(builtins, name) for name in SAFE_BUILTIN_NAMES}


def main() -> None:
    raw = sys.stdin.read()
    payload = json.loads(raw)
    code: str = payload["code"]
    test_cases: list[dict[str, Any]] = payload.get("test_cases", [])

    env: dict[str, Any] = {"__builtins__": _safe_builtins()}
    buf = io.StringIO()

    try:
        with redirect_stdout(buf):
            exec(compile(code, "<player_code>", "exec"), env, env)  # noqa: S102
    except Exception as exc:
        print(
            json.dumps({
                "ok": False,
                "passed": False,
                "error": f"{type(exc).__name__}: {exc}",
                "stdout": buf.getvalue()[:MAX_OUTPUT_CHARS],
                "details": [],
            })
        )
        return

    details: list[dict[str, Any]] = []
    all_passed = True
    for case in test_cases:
        expr = case["call"]
        expected = case["expected"]
        try:
            with redirect_stdout(buf):
                actual = eval(compile(expr, "<test_case>", "eval"), env, env)  # noqa: S307
            matched = actual == expected
            if not matched:
                all_passed = False
            details.append({
                "call": expr,
                "expected": expected,
                "actual": actual,
                "passed": matched,
            })
        except Exception as exc:
            all_passed = False
            details.append({
                "call": expr,
                "expected": expected,
                "actual": f"{type(exc).__name__}: {exc}",
                "passed": False,
            })

    print(
        json.dumps({
            "ok": True,
            "passed": all_passed,
            "error": None,
            "stdout": buf.getvalue()[:MAX_OUTPUT_CHARS],
            "details": details,
        })
    )


if __name__ == "__main__":
    main()
