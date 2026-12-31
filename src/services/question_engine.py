"""Validates player submissions across all educational question formats."""

from __future__ import annotations

from dataclasses import dataclass

from src.models.question import Question, QuestionFormat
from src.services.code_runner import SafeCodeRunner


@dataclass(frozen=True)
class CheckResult:
    """Normalized answer validation output."""

    is_correct: bool
    feedback: str
    stdout: str = ""


class QuestionEngine:
    """Dispatches validation to MCQ, text, isolated Python, or SQL evaluators."""

    def __init__(self, code_runner: SafeCodeRunner | None = None) -> None:
        self._runner = code_runner or SafeCodeRunner()

    def check_answer(self, question: Question, submission: str) -> CheckResult:
        """Evaluate `submission` for `question` without mutating any game state."""
        cleaned = submission.strip()

        if question.format in (QuestionFormat.CODE_WRITE, QuestionFormat.DEBUG_CODE):
            cases = list(question.payload.get("test_cases", []))
            res = self._runner.run_python(submission, cases)
            if res.passed:
                return CheckResult(
                    True,
                    f"All {len(cases)} test cases passed! Digit unlocked.",
                    res.stdout,
                )
            if res.error:
                return CheckResult(False, res.error, res.stdout)
            failed = next((d for d in res.details if not d.get("passed")), None)
            if failed:
                msg = (
                    f"Failed: {failed['call']} returned {failed['actual']!r}, "
                    f"expected {failed['expected']!r}."
                )
                return CheckResult(False, msg, res.stdout)
            return CheckResult(False, "One or more test cases failed.", res.stdout)

        if question.format == QuestionFormat.SQL_QUERY:
            schema_sql = str(question.payload.get("schema_sql", ""))
            expected_rows = list(question.payload.get("expected_rows", []))
            res = self._runner.run_sql(submission, schema_sql, expected_rows)
            if res.passed:
                return CheckResult(True, "Query returned the exact expected rows! Digit unlocked.")
            return CheckResult(False, res.error or "Query output did not match expected rows.")

        # MCQ, Predict Output, Find Error, Short Answer
        expected = str(question.payload.get("answer", "")).strip()
        if not cleaned:
            return CheckResult(False, "Please enter or select an answer first.")
        if cleaned.lower() == expected.lower():
            return CheckResult(True, "Correct! Passcode digit unlocked.")
        return CheckResult(False, "Not quite right — try again or use a hint.")
