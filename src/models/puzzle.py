"""Domain model for the 5-digit mystery box lock guarding every level."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class DigitState(StrEnum):
    """State of each passcode digit in a level's 5-digit mystery box."""

    LOCKED = "locked"
    SOLVED = "solved"      # Earned legitimately (gold)
    BYPASSED = "bypassed"  # Unlocked via Skip & Learn (amber)


@dataclass
class MysteryBox:
    """Tracks the 5 passcode digits unlocked by solving or skipping questions."""

    title: str
    description: str
    digit_count: int = 5
    states: dict[str, DigitState] = field(default_factory=dict)
    codes: dict[str, str] = field(default_factory=dict)
    attempts: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for i in range(self.digit_count):
            key = str(i)
            self.states.setdefault(key, DigitState.LOCKED)
            self.attempts.setdefault(key, 0)

    def get_state(self, index: int) -> DigitState:
        return self.states.get(str(index), DigitState.LOCKED)

    def get_digit(self, index: int) -> str:
        key = str(index)
        if self.get_state(index) == DigitState.LOCKED:
            return "?"
        return self.codes.get(key, "?")

    def get_attempts(self, index: int) -> int:
        return self.attempts.get(str(index), 0)

    def record_wrong_attempt(self, index: int) -> int:
        key = str(index)
        self.attempts[key] = self.attempts.get(key, 0) + 1
        return self.attempts[key]

    def unlock_solved(self, index: int, digit: str) -> None:
        key = str(index)
        self.states[key] = DigitState.SOLVED
        self.codes[key] = str(digit)

    def unlock_bypassed(self, index: int, digit: str) -> None:
        """Unlock digit after Skip & Learn so players are never soft-locked."""
        key = str(index)
        if self.states.get(key) != DigitState.SOLVED:
            self.states[key] = DigitState.BYPASSED
            self.codes[key] = str(digit)

    @property
    def is_unlocked(self) -> bool:
        return all(self.get_state(i) != DigitState.LOCKED for i in range(self.digit_count))

    @property
    def solved_count(self) -> int:
        return sum(1 for i in range(self.digit_count) if self.get_state(i) == DigitState.SOLVED)

    @property
    def bypassed_count(self) -> int:
        return sum(1 for i in range(self.digit_count) if self.get_state(i) == DigitState.BYPASSED)

    def to_dicts(self) -> tuple[dict[str, str], dict[str, str], dict[str, int]]:
        return (
            {k: v.value for k, v in self.states.items()},
            dict(self.codes),
            dict(self.attempts),
        )
