"""Domain models for achievements and player profile state."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Achievement:
    """Metadata describing an unlockable achievement badge."""

    achievement_id: str
    title: str
    description: str
    rule_key: str
    threshold: int = 1


@dataclass
class PlayerProfile:
    """Lightweight representation of the active player's identity and mode."""

    name: str = "Detective"
    slot_number: int = 1
    save_id: int | None = None
