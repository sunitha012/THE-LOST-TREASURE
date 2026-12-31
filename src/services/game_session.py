"""Live GameSession coordinating gameplay state, MysteryBoxes, and SQLite saves."""

from __future__ import annotations

import json
from typing import Any

from config.settings import MODE_RULES, TOTAL_LEVELS, GameMode
from src.data_access.database import utc_now_iso
from src.data_access.level_loader import LevelLoader
from src.data_access.save_manager import SaveManager
from src.models.clue import Clue, Inventory, InventoryItem
from src.models.puzzle import DigitState, MysteryBox
from src.services.achievement_service import check_new_achievements
from src.services.ending_evaluator import EndingResult, evaluate_ending
from src.services.score_calculator import calculate_question_points


class GameSession:
    """In-memory active playthrough backed by atomic SQLite persistence."""

    def __init__(
        self,
        save_manager: SaveManager,
        loader: LevelLoader,
        state: dict[str, Any],
    ) -> None:
        self._save_mgr = save_manager
        self._loader = loader

        slot = state["slot"]
        self.save_id: int = int(slot["id"])
        self.slot_number: int = int(slot["slot_number"])
        self.player_name: str = str(slot["player_name"])
        self.mode: GameMode = GameMode(str(slot["mode"]))
        self.current_level_id: int = int(slot["current_level_id"])
        self.total_score: int = int(slot["total_score"])
        self.streak: int = int(slot["streak"])
        self.best_streak: int = int(slot["best_streak"])
        self.total_hints_used: int = int(slot["total_hints_used"])
        self.total_time_sec: float = float(slot["total_time_sec"])
        self.ending_id: str | None = slot.get("ending_id")

        self.inventory = Inventory()
        for c in state["clues"]:
            self.inventory.add_clue(
                Clue(
                    clue_id=str(c["clue_id"]),
                    level_id=int(c["level_id"]),
                    title=str(c["title"]),
                    description=str(c["description"]),
                    is_critical=bool(c["is_critical"]),
                    collected_at=str(c["collected_at"]),
                )
            )
        for item in state["inventory"]:
            self.inventory.add_item(
                InventoryItem(
                    item_id=str(item["item_id"]),
                    level_id=int(item["level_id"]),
                    name=str(item["name"]),
                    description=str(item["description"]),
                    icon_key=str(item.get("icon_key", "item_default")),
                    acquired_at=str(item["acquired_at"]),
                )
            )

        self.decisions: dict[str, str] = dict(state["decisions"])
        self.decision_levels: dict[str, int] = {k: 1 for k in self.decisions}
        self.achievements: set[str] = set(state["achievements"])
        self.attempts: list[dict[str, Any]] = list(state.get("attempts", []))

        # Level progress tracking across 1..15
        self.level_status: dict[int, str] = {
            lid: ("unlocked" if lid == 1 else "locked") for lid in range(1, TOTAL_LEVELS + 1)
        }
        self.level_hints: dict[int, int] = {lid: 0 for lid in range(1, TOTAL_LEVELS + 1)}
        self.level_skips: dict[int, int] = {lid: 0 for lid in range(1, TOTAL_LEVELS + 1)}
        self.level_completed_at: dict[int, str | None] = {
            lid: None for lid in range(1, TOTAL_LEVELS + 1)
        }
        self.boxes: dict[int, MysteryBox] = {}

        for row in state["levels"]:
            lid = int(row["level_id"])
            self.level_status[lid] = str(row["status"])
            self.level_hints[lid] = int(row["hints_used"])
            self.level_skips[lid] = int(row["skips_used"])
            self.level_completed_at[lid] = row.get("completed_at")
            lvl_data = self._loader.load_level(lid)
            raw_states = json.loads(row["lock_digits_json"])
            raw_codes = json.loads(row["lock_codes_json"])
            raw_attempts = json.loads(row["digit_attempts_json"])
            self.boxes[lid] = MysteryBox(
                title=lvl_data.box_title,
                description=lvl_data.box_description,
                states={k: DigitState(v) for k, v in raw_states.items()},
                codes={k: str(v) for k, v in raw_codes.items()},
                attempts={k: int(v) for k, v in raw_attempts.items()},
            )

    def get_box(self, level_id: int) -> MysteryBox:
        if level_id not in self.boxes:
            lvl = self._loader.load_level(level_id)
            self.boxes[level_id] = MysteryBox(title=lvl.box_title, description=lvl.box_description)
        return self.boxes[level_id]

    def is_level_unlocked(self, level_id: int) -> bool:
        return self.level_status.get(level_id, "locked") != "locked"

    def is_level_completed(self, level_id: int) -> bool:
        return self.level_status.get(level_id) == "completed"

    @property
    def completed_count(self) -> int:
        return sum(1 for s in self.level_status.values() if s == "completed")

    def add_clue(self, clue: Clue) -> bool:
        added = self.inventory.add_clue(clue)
        if added:
            self.total_score += 25
            self.save()
        return added

    def add_item(self, item: InventoryItem) -> bool:
        added = self.inventory.add_item(item)
        if added:
            self.total_score += 20
            self.save()
        return added

    def set_decision(self, key: str, value: str, level_id: int) -> None:
        self.decisions[key] = value
        self.decision_levels[key] = level_id
        self.save()

    def can_use_hint(self, level_id: int) -> bool:
        limit = MODE_RULES[self.mode].max_hints_per_level
        return limit is None or self.level_hints.get(level_id, 0) < limit

    def use_hint(self, level_id: int) -> bool:
        if not self.can_use_hint(level_id):
            return False
        self.level_hints[level_id] = self.level_hints.get(level_id, 0) + 1
        self.total_hints_used += 1
        self.save()
        return True

    def can_skip(self, level_id: int, digit_index: int) -> tuple[bool, str]:
        rules = MODE_RULES[self.mode]
        box = self.get_box(level_id)
        if rules.require_attempt_before_skip and box.get_attempts(digit_index) < 1:
            return False, "Challenge Mode requires at least 1 real attempt before skipping."
        if (
            rules.max_skips_per_level is not None
            and self.level_skips.get(level_id, 0) >= rules.max_skips_per_level
        ):
            return False, "Challenge Mode allows at most 1 Skip & Learn per level."
        return True, ""

    def record_question_result(
        self,
        *,
        level_id: int,
        question_id: str,
        category: str,
        digit_index: int,
        digit_value: str,
        submitted_answer: str,
        is_correct: bool,
        was_skipped: bool,
        hints_used_on_question: int,
        time_spent_sec: float,
    ) -> tuple[int, bool, list[dict[str, Any]]]:
        """Record attempt, update box/score/streak, check level completion & badges.

        Returns `(points_awarded, level_just_completed, newly_unlocked_achievements)`.
        """
        box = self.get_box(level_id)
        was_solved_before = self.level_status.get(level_id) == "completed"

        if was_skipped:
            self.streak = 0
            self.level_skips[level_id] = self.level_skips.get(level_id, 0) + 1
            box.unlock_bypassed(digit_index, digit_value)
        elif is_correct:
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            box.unlock_solved(digit_index, digit_value)
        else:
            self.streak = 0
            box.record_wrong_attempt(digit_index)

        points = calculate_question_points(
            mode=self.mode,
            is_correct=is_correct,
            was_skipped=was_skipped,
            hints_used=hints_used_on_question,
            time_spent_sec=time_spent_sec,
            streak_after=self.streak,
        )
        self.total_score += points

        self._save_mgr.saves.record_attempt(
            self.save_id,
            question_id=question_id,
            level_id=level_id,
            category=category,
            submitted_answer=submitted_answer,
            is_correct=is_correct,
            was_skipped=was_skipped,
            hints_used=hints_used_on_question,
            time_spent_sec=time_spent_sec,
            points_awarded=points,
        )
        self.attempts.append({
            "question_id": question_id,
            "level_id": level_id,
            "category": category,
            "is_correct": int(is_correct),
            "was_skipped": int(was_skipped),
            "points_awarded": points,
        })

        level_just_completed = False
        if box.is_unlocked and not was_solved_before:
            self.level_status[level_id] = "completed"
            self.level_completed_at[level_id] = utc_now_iso()
            self.total_score += 200
            level_just_completed = True
            next_id = level_id + 1
            if next_id <= TOTAL_LEVELS and self.level_status.get(next_id) == "locked":
                self.level_status[next_id] = "unlocked"
                self.current_level_id = next_id
        elif self.level_status.get(level_id) == "unlocked":
            self.level_status[level_id] = "in_progress"

        unlocked = self._evaluate_achievements()
        self.save()
        return points, level_just_completed, unlocked

    def evaluate_final_ending(self) -> EndingResult:
        """Compute and persist the ending when Level 15 is completed."""
        solved_q = sum(1 for a in self.attempts if int(a.get("is_correct", 0)) == 1)
        total_q = len(self.attempts)
        ch5_skips = sum(self.get_box(lid).bypassed_count for lid in (13, 14, 15))
        all_solved = all(self.get_box(lid).bypassed_count == 0 for lid in range(1, 16))
        result = evaluate_ending(
            final_accusation=self.decisions.get("final_accusation"),
            critical_clues_found=self.inventory.critical_clue_count,
            total_solved_questions=solved_q,
            total_questions_answered=max(1, total_q),
            chapter_5_skipped_count=ch5_skips,
            all_treasure_boxes_solved=all_solved,
        )
        self.ending_id = result.ending_id
        self._evaluate_achievements()
        self.save()
        return result

    def _evaluate_achievements(self) -> list[dict[str, Any]]:
        metrics = {
            "clues_collected": len(self.inventory.clues),
            "levels_completed": self.completed_count,
            "best_streak": self.best_streak,
            "total_score": self.total_score,
            "ending_master": 1 if self.ending_id == "master_detective" else 0,
        }
        newly = check_new_achievements(
            self._loader.load_achievements(),
            self.achievements,
            metrics,
        )
        for ach in newly:
            self.achievements.add(str(ach["id"]))
        return newly

    def save(self) -> None:
        """Persist the complete session snapshot atomically into SQLite."""
        chapter = ((self.current_level_id - 1) // 3) + 1
        label = f"Slot {self.slot_number} — Ch {chapter} • Lv {self.current_level_id}"
        levels_payload = []
        for lid in range(1, TOTAL_LEVELS + 1):
            status = self.level_status.get(lid, "locked")
            if status == "locked" and lid not in self.boxes:
                continue
            states, codes, attempts = self.get_box(lid).to_dicts()
            levels_payload.append({
                "level_id": lid,
                "status": status,
                "lock_digits": states,
                "lock_codes": codes,
                "digit_attempts": attempts,
                "hints_used": self.level_hints.get(lid, 0),
                "skips_used": self.level_skips.get(lid, 0),
                "completed_at": self.level_completed_at.get(lid),
            })

        self._save_mgr.saves.save_snapshot(
            self.save_id,
            slot_data={
                "label": label,
                "mode": self.mode.value,
                "current_level_id": self.current_level_id,
                "total_score": self.total_score,
                "streak": self.streak,
                "best_streak": self.best_streak,
                "total_hints_used": self.total_hints_used,
                "total_time_sec": int(self.total_time_sec),
                "ending_id": self.ending_id,
            },
            levels=levels_payload,
            clues=[
                {
                    "clue_id": c.clue_id,
                    "level_id": c.level_id,
                    "title": c.title,
                    "description": c.description,
                    "is_critical": c.is_critical,
                    "collected_at": c.collected_at,
                }
                for c in self.inventory.clues
            ],
            inventory=[
                {
                    "item_id": i.item_id,
                    "level_id": i.level_id,
                    "name": i.name,
                    "description": i.description,
                    "icon_key": i.icon_key,
                    "acquired_at": i.acquired_at,
                }
                for i in self.inventory.items
            ],
            decisions=[
                {
                    "decision_key": k,
                    "decision_value": v,
                    "level_id": self.decision_levels.get(k, self.current_level_id),
                }
                for k, v in self.decisions.items()
            ],
            achievements=sorted(self.achievements),
        )
