"""Domain models for chapters, levels, rooms, and clickable hotspots."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Hotspot:
    """An interactive rectangular region inside a 1280x720 room."""

    hotspot_id: str
    label: str
    kind: str  # "clue" | "item" | "inspect" | "box" | "suspect"
    rect: tuple[int, int, int, int]  # (x, y, w, h) in virtual canvas coordinates
    inspect_text: str
    sprite_key: str | None = None
    clue_id: str | None = None
    clue_title: str | None = None
    clue_description: str | None = None
    is_critical_clue: bool = False
    item_id: str | None = None
    item_name: str | None = None
    item_description: str | None = None
    suspect_id: str | None = None
    decision_key: str | None = None
    decision_value: str | None = None


@dataclass(frozen=True)
class LevelData:
    """Static definition of a single playable mystery level loaded from JSON."""

    level_id: int
    chapter_id: int
    chapter_title: str
    title: str
    subtitle: str
    background_key: str
    intro_text: str
    objective_text: str
    completion_text: str
    box_title: str
    box_description: str
    hotspots: list[Hotspot] = field(default_factory=list)
    suspect_id: str | None = None
    is_finale: bool = False
    requires_clues_for_box: int = 1
