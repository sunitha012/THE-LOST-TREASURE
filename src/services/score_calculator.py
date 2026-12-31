"""Mode-aware scoring calculation for educational questions."""

from __future__ import annotations

from config.settings import MODE_RULES, SKIP_POINTS_AWARDED, GameMode


def calculate_question_points(
    *,
    mode: GameMode,
    is_correct: bool,
    was_skipped: bool,
    hints_used: int,
    time_spent_sec: float,
    streak_after: int,
) -> int:
    """Compute points awarded for a single question submission."""
    if was_skipped or not is_correct:
        return SKIP_POINTS_AWARDED

    rules = MODE_RULES[mode]
    score = rules.base_question_points
    score -= hints_used * rules.hint_penalty_points

    if rules.time_limit_seconds is not None and rules.time_bonus_multiplier > 0.0:
        remaining = max(0.0, rules.time_limit_seconds - time_spent_sec)
        score += int((remaining / 4.0) * rules.time_bonus_multiplier)

    # Small streak bonus for consecutive correct solves.
    if streak_after >= 2:
        score += min(40, (streak_after - 1) * 10)

    return max(20, score)
