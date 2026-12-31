"""Domain model for educational questions supporting multiple formats."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class QuestionFormat(StrEnum):
    """Supported interactive educational question formats."""

    MCQ = "mcq"
    PREDICT_OUTPUT = "predict_output"
    FIND_ERROR = "find_error"
    DEBUG_CODE = "debug_code"
    CODE_WRITE = "code_write"
    SQL_QUERY = "sql_query"
    SHORT_ANSWER = "short_answer"


@dataclass(frozen=True)
class Question:
    """Immutable educational challenge attached to a mystery box passcode digit."""

    question_id: str
    level_id: int | None
    slot_index: int
    category: str
    format: QuestionFormat
    difficulty: int
    is_story_fixed: bool
    prompt: str
    payload: dict[str, Any]
    hint: str
    explanation: str

    @property
    def options(self) -> list[str]:
        raw = self.payload.get("options", [])
        return [str(o) for o in raw]

    @property
    def code_snippet(self) -> str:
        return str(self.payload.get("code", ""))

    @property
    def starter_code(self) -> str:
        return str(self.payload.get("starter_code", ""))

    @property
    def digit_value(self) -> str:
        return str(self.payload.get("digit", (self.slot_index + 3) % 10))

    @property
    def is_text_editor_format(self) -> bool:
        return self.format in (
            QuestionFormat.CODE_WRITE,
            QuestionFormat.DEBUG_CODE,
            QuestionFormat.SQL_QUERY,
        )

    @property
    def is_single_line_input(self) -> bool:
        return self.format in (QuestionFormat.SHORT_ANSWER, QuestionFormat.PREDICT_OUTPUT) and (
            not self.options
        )
