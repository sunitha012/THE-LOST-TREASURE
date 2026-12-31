"""Domain models for clues, journal evidence, and the player inventory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Clue:
    """A piece of mystery evidence recorded in the Detective's Journal."""

    clue_id: str
    level_id: int
    title: str
    description: str
    is_critical: bool = False
    collected_at: str = ""


@dataclass(frozen=True)
class InventoryItem:
    """A physical item carried by the player during the investigation."""

    item_id: str
    level_id: int
    name: str
    description: str
    icon_key: str = "item_default"
    acquired_at: str = ""


class Inventory:
    """Encapsulated collection preventing duplicate items and clues."""

    def __init__(self) -> None:
        self._items: dict[str, InventoryItem] = {}
        self._clues: dict[str, Clue] = {}

    def add_item(self, item: InventoryItem) -> bool:
        """Add an item if not already carried. Return True if newly added."""
        if item.item_id in self._items:
            return False
        self._items[item.item_id] = item
        return True

    def has_item(self, item_id: str) -> bool:
        return item_id in self._items

    def remove_item(self, item_id: str) -> bool:
        return self._items.pop(item_id, None) is not None

    @property
    def items(self) -> list[InventoryItem]:
        return list(self._items.values())

    def add_clue(self, clue: Clue) -> bool:
        """Record a clue in the journal if not already collected."""
        if clue.clue_id in self._clues:
            return False
        self._clues[clue.clue_id] = clue
        return True

    def has_clue(self, clue_id: str) -> bool:
        return clue_id in self._clues

    @property
    def clues(self) -> list[Clue]:
        return list(self._clues.values())

    @property
    def critical_clue_count(self) -> int:
        return sum(1 for c in self._clues.values() if c.is_critical)

    def clear(self) -> None:
        self._items.clear()
        self._clues.clear()
