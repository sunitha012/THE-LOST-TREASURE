"""Data loader turning JSON content files and SQLite rows into domain models."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config.settings import DATA_DIR, TOTAL_LEVELS
from src.core.exceptions import LevelDataError
from src.data_access.repositories import QuestionRepository
from src.models.level import Hotspot, LevelData
from src.models.question import Question, QuestionFormat
from src.models.suspect import DialogueChoice, DialogueNode, Suspect

logger = logging.getLogger("the_lost_treasure.loader")


class LevelLoader:
    """Loads levels, suspects, achievements, and level questions."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self._data_dir = data_dir or DATA_DIR
        self._level_cache: dict[int, LevelData] = {}
        self._suspect_cache: dict[str, Suspect] = {}
        self._achievements_cache: list[dict[str, Any]] | None = None

    def load_level(self, level_id: int) -> LevelData:
        """Load one level JSON by ID (1..15)."""
        if level_id in self._level_cache:
            return self._level_cache[level_id]

        chapter_id = ((level_id - 1) // 3) + 1
        level_path = (
            self._data_dir / "levels" / f"chapter_{chapter_id}" / f"level_{level_id:02d}.json"
        )
        if not level_path.exists():
            raise LevelDataError(f"Missing level definition: {level_path}")

        try:
            raw = json.loads(level_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise LevelDataError(f"Invalid JSON in {level_path}: {exc}") from exc

        hotspots = [
            Hotspot(
                hotspot_id=h["id"],
                label=h["label"],
                kind=h["kind"],
                rect=(int(h["rect"][0]), int(h["rect"][1]), int(h["rect"][2]), int(h["rect"][3])),
                inspect_text=h["inspect_text"],
                sprite_key=h.get("sprite_key"),
                clue_id=h.get("clue_id"),
                clue_title=h.get("clue_title"),
                clue_description=h.get("clue_description"),
                is_critical_clue=bool(h.get("is_critical_clue", False)),
                item_id=h.get("item_id"),
                item_name=h.get("item_name"),
                item_description=h.get("item_description"),
                suspect_id=h.get("suspect_id"),
                decision_key=h.get("decision_key"),
                decision_value=h.get("decision_value"),
            )
            for h in raw.get("hotspots", [])
        ]

        level = LevelData(
            level_id=int(raw["level_id"]),
            chapter_id=int(raw["chapter_id"]),
            chapter_title=str(raw["chapter_title"]),
            title=str(raw["title"]),
            subtitle=str(raw["subtitle"]),
            background_key=str(raw["background_key"]),
            intro_text=str(raw["intro_text"]),
            objective_text=str(raw["objective_text"]),
            completion_text=str(raw["completion_text"]),
            box_title=str(raw["box_title"]),
            box_description=str(raw["box_description"]),
            hotspots=hotspots,
            suspect_id=raw.get("suspect_id"),
            is_finale=bool(raw.get("is_finale", False)),
            requires_clues_for_box=int(raw.get("requires_clues_for_box", 1)),
        )
        self._level_cache[level_id] = level
        return level

    def load_all_levels(self) -> list[LevelData]:
        return [self.load_level(lvl_id) for lvl_id in range(1, TOTAL_LEVELS + 1)]

    def load_suspect(self, suspect_id: str) -> Suspect:
        """Load one suspect JSON dialogue graph."""
        if suspect_id in self._suspect_cache:
            return self._suspect_cache[suspect_id]

        path = self._data_dir / "suspects" / f"{suspect_id}.json"
        if not path.exists():
            raise LevelDataError(f"Missing suspect file: {path}")

        raw = json.loads(path.read_text(encoding="utf-8"))
        nodes: dict[str, DialogueNode] = {}
        for node_raw in raw["nodes"]:
            choices = [
                DialogueChoice(
                    label=c["label"],
                    next_node_id=c.get("next_node_id"),
                    decision_key=c.get("decision_key"),
                    decision_value=c.get("decision_value"),
                    requires_clue=c.get("requires_clue"),
                    grants_clue_id=c.get("grants_clue_id"),
                    grants_clue_title=c.get("grants_clue_title"),
                    grants_clue_desc=c.get("grants_clue_desc"),
                    is_critical_clue=bool(c.get("is_critical_clue", False)),
                )
                for c in node_raw.get("choices", [])
            ]
            node = DialogueNode(
                node_id=node_raw["id"],
                speaker=node_raw.get("speaker", raw["name"]),
                mood=node_raw.get("mood", "neutral"),
                text=node_raw["text"],
                choices=choices,
            )
            nodes[node.node_id] = node

        suspect = Suspect(
            suspect_id=raw["suspect_id"],
            name=raw["name"],
            role=raw["role"],
            personality=raw["personality"],
            motive_summary=raw["motive_summary"],
            portrait_key=raw["portrait_key"],
            nodes=nodes,
            start_node_id=raw.get("start_node_id", "start"),
        )
        self._suspect_cache[suspect_id] = suspect
        return suspect

    def load_achievements(self) -> list[dict[str, Any]]:
        if self._achievements_cache is not None:
            return self._achievements_cache
        path = self._data_dir / "achievements.json"
        if not path.exists():
            return []
        self._achievements_cache = json.loads(path.read_text(encoding="utf-8"))
        return self._achievements_cache

    def load_level_questions(self, repo: QuestionRepository, level_id: int) -> list[Question]:
        """Fetch 5 ordered Question objects for `level_id` from SQLite."""
        rows = repo.get_for_level(level_id)
        questions: list[Question] = []
        for row in rows:
            questions.append(
                Question(
                    question_id=str(row["id"]),
                    level_id=row["level_id"],
                    slot_index=int(row["slot_index"] or 0),
                    category=str(row["category"]),
                    format=QuestionFormat(str(row["format"])),
                    difficulty=int(row["difficulty"]),
                    is_story_fixed=bool(row["is_story_fixed"]),
                    prompt=str(row["prompt"]),
                    payload=json.loads(row["payload_json"]),
                    hint=str(row["hint"]),
                    explanation=str(row["explanation"]),
                )
            )
        return questions
