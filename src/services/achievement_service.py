"""Evaluates unlockable achievement badges based on live session state."""

from __future__ import annotations

from typing import Any


def check_new_achievements(
    definitions: list[dict[str, Any]],
    already_unlocked: set[str],
    metrics: dict[str, int],
) -> list[dict[str, Any]]:
    """Return newly unlocked achievement dicts whose rule threshold is now met."""
    newly_unlocked: list[dict[str, Any]] = []
    for ach in definitions:
        ach_id = str(ach["id"])
        if ach_id in already_unlocked:
            continue
        rule_key = str(ach["rule_key"])
        threshold = int(ach.get("threshold", 1))
        if metrics.get(rule_key, 0) >= threshold:
            newly_unlocked.append(ach)
    return newly_unlocked
