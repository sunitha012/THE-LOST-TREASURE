"""High-level SaveManager coordinating profiles, slots, and persisted settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from config.settings import GameMode
from src.data_access.database import Database
from src.data_access.repositories import (
    PlayerRepository,
    QuestionRepository,
    SaveRepository,
    SettingsRepository,
)


@dataclass(frozen=True)
class SaveSlotSummary:
    """Lightweight summary displayed on Main Menu and Save/Load screens."""

    save_id: int
    slot_number: int
    player_name: str
    label: str
    mode: GameMode
    current_level_id: int
    total_score: int
    updated_at: str


class SaveManager:
    """Coordinates SQLite persistence for saves, settings, and question stats."""

    MAX_SLOTS = 3

    def __init__(self, db: Database) -> None:
        self.db = db
        self.players = PlayerRepository(db)
        self.settings = SettingsRepository(db)
        self.questions = QuestionRepository(db)
        self.saves = SaveRepository(db)

    def has_any_save(self) -> bool:
        return self.saves.get_latest_slot() is not None

    def list_slot_summaries(self) -> list[SaveSlotSummary]:
        rows = self.saves.list_slots()
        return [
            SaveSlotSummary(
                save_id=int(r["id"]),
                slot_number=int(r["slot_number"]),
                player_name=str(r["player_name"]),
                label=str(r["label"]),
                mode=GameMode(str(r["mode"])),
                current_level_id=int(r["current_level_id"]),
                total_score=int(r["total_score"]),
                updated_at=str(r["updated_at"]),
            )
            for r in rows
        ]

    def get_latest_save_summary(self) -> SaveSlotSummary | None:
        r = self.saves.get_latest_slot()
        if r is None:
            return None
        return SaveSlotSummary(
            save_id=int(r["id"]),
            slot_number=int(r["slot_number"]),
            player_name=str(r["player_name"]),
            label=str(r["label"]),
            mode=GameMode(str(r["mode"])),
            current_level_id=int(r["current_level_id"]),
            total_score=int(r["total_score"]),
            updated_at=str(r["updated_at"]),
        )

    def create_new_game(
        self,
        player_name: str,
        mode: GameMode,
        slot_number: int = 1,
        label: str | None = None,
    ) -> dict[str, Any]:
        """Create (or reset) a save slot and return its full initial state."""
        slot_num = max(1, min(self.MAX_SLOTS, slot_number))
        player_id = self.players.get_or_create(player_name)
        save_label = label or f"Slot {slot_num} — Chapter 1"
        save_id = self.saves.create_or_reset_slot(
            player_id=player_id,
            slot_number=slot_num,
            label=save_label,
            mode=mode.value,
        )
        return self.saves.load_full_state(save_id)

    def load_slot(self, slot_number: int) -> dict[str, Any] | None:
        row = self.saves.get_slot(slot_number)
        if row is None:
            return None
        return self.saves.load_full_state(int(row["id"]))

    def load_latest(self) -> dict[str, Any] | None:
        row = self.saves.get_latest_slot()
        if row is None:
            return None
        return self.saves.load_full_state(int(row["id"]))

    def delete_slot(self, slot_number: int) -> None:
        self.saves.delete_slot(slot_number)

    def save_audio_and_mode_settings(
        self,
        *,
        music_volume: float,
        sfx_volume: float,
        muted: bool,
        default_mode: GameMode,
    ) -> None:
        self.settings.set_value("music_volume", round(music_volume, 3))
        self.settings.set_value("sfx_volume", round(sfx_volume, 3))
        self.settings.set_value("muted", bool(muted))
        self.settings.set_value("default_mode", default_mode.value)

    def load_audio_and_mode_settings(self) -> dict[str, Any]:
        mode_raw = self.settings.get_value("default_mode", GameMode.LEARNING.value)
        mode = GameMode(mode_raw) if mode_raw in ("learning", "challenge") else GameMode.LEARNING
        return {
            "music_volume": float(self.settings.get_value("music_volume", 0.55)),
            "sfx_volume": float(self.settings.get_value("sfx_volume", 0.75)),
            "muted": bool(self.settings.get_value("muted", False)),
            "default_mode": mode,
        }
