"""Comprehensive automated test suite covering all THE LOST TREASURE systems."""

from __future__ import annotations

import json
from pathlib import Path

import pygame
import pytest

from config.settings import DATA_DIR, TOTAL_LEVELS, VIRTUAL_SIZE, GameMode
from src.core.asset_manager import AssetManager
from src.core.audio_manager import AudioManager
from src.core.context import GameContext
from src.core.screen_manager import ScreenManager
from src.data_access.database import Database
from src.data_access.level_loader import LevelLoader
from src.data_access.save_manager import SaveManager
from src.models.clue import Clue, Inventory, InventoryItem
from src.models.puzzle import DigitState, MysteryBox
from src.services.achievement_service import check_new_achievements
from src.services.code_runner import SafeCodeRunner, validate_python_ast
from src.services.ending_evaluator import evaluate_ending
from src.services.game_session import GameSession
from src.services.question_engine import QuestionEngine
from src.services.score_calculator import calculate_question_points
from src.ui.code_editor import TextEditor


@pytest.fixture(scope="module", autouse=True)
def init_pygame() -> None:
    pygame.font.init()


@pytest.fixture()
def seeded_db(tmp_path: Path) -> Database:
    db = Database(tmp_path / "test_game.db")
    q_file = DATA_DIR / "questions" / "questions_bank.json"
    questions = json.loads(q_file.read_text(encoding="utf-8"))
    SaveManager(db).questions.upsert_many(questions)
    yield db
    db.close()


def test_all_15_levels_and_3_suspects_load_cleanly(seeded_db: Database) -> None:
    loader = LevelLoader()
    levels = loader.load_all_levels()
    assert len(levels) == TOTAL_LEVELS
    q_repo = SaveManager(seeded_db).questions
    assert q_repo.count() == 75

    for lvl in levels:
        qs = loader.load_level_questions(q_repo, lvl.level_id)
        assert len(qs) == 5, f"Level {lvl.level_id} expected 5 questions, got {len(qs)}"
        assert any(h.kind == "box" for h in lvl.hotspots), f"Level {lvl.level_id} missing box"

    for sid in ("richard", "eleanor", "victor"):
        suspect = loader.load_suspect(sid)
        assert suspect.start_node_id in suspect.nodes
        assert len(suspect.nodes) >= 4


def test_database_save_load_roundtrip_and_cascade(seeded_db: Database) -> None:
    mgr = SaveManager(seeded_db)
    loader = LevelLoader()
    assert mgr.has_any_save() is False

    # Settings round-trip
    mgr.save_audio_and_mode_settings(
        music_volume=0.33,
        sfx_volume=0.88,
        muted=True,
        default_mode=GameMode.CHALLENGE,
    )
    loaded_cfg = mgr.load_audio_and_mode_settings()
    assert loaded_cfg["music_volume"] == pytest.approx(0.33)
    assert loaded_cfg["sfx_volume"] == pytest.approx(0.88)
    assert loaded_cfg["muted"] is True
    assert loaded_cfg["default_mode"] == GameMode.CHALLENGE

    # Create slot 1 & mutate full session state
    state = mgr.create_new_game("Ada", GameMode.LEARNING, slot_number=1)
    session = GameSession(mgr, loader, state)
    session.add_clue(Clue("c1", 1, "Wax Seal", "Dated 1998", is_critical=True))
    session.add_item(InventoryItem("i1", 1, "Brass Key", "Opens Study"))
    session.set_decision("trusted_eleanor", "true", 8)
    session.record_question_result(
        level_id=1,
        question_id="q01_0",
        category="Mystery Clue",
        digit_index=0,
        digit_value="4",
        submitted_answer="1998",
        is_correct=True,
        was_skipped=False,
        hints_used_on_question=0,
        time_spent_sec=5.0,
    )
    assert mgr.has_any_save() is True

    # Reload into a brand-new GameSession and verify exact persistence
    reloaded = GameSession(mgr, loader, mgr.load_slot(1))  # type: ignore[arg-type]
    assert reloaded.player_name == "Ada"
    assert reloaded.inventory.has_clue("c1")
    assert reloaded.inventory.has_item("i1")
    assert reloaded.decisions["trusted_eleanor"] == "true"
    assert reloaded.get_box(1).get_state(0) == DigitState.SOLVED
    assert reloaded.get_box(1).get_digit(0) == "4"
    assert "first_clue" in reloaded.achievements

    # Delete slot cascades cleanly
    mgr.delete_slot(1)
    assert mgr.has_any_save() is False
    assert mgr.load_slot(1) is None


def test_inventory_duplicate_prevention() -> None:
    inv = Inventory()
    clue = Clue("c_test", 1, "Map", "West 270", is_critical=True)
    assert inv.add_clue(clue) is True
    assert inv.add_clue(clue) is False
    assert inv.critical_clue_count == 1

    item = InventoryItem("k_test", 1, "Key", "Iron key")
    assert inv.add_item(item) is True
    assert inv.add_item(item) is False
    assert inv.remove_item("k_test") is True
    assert inv.has_item("k_test") is False


def test_safe_code_runner_security_and_execution() -> None:
    runner = SafeCodeRunner(timeout_sec=1.5)

    # Blocks dangerous constructs statically
    assert validate_python_ast("import os\nos.listdir('.')") is not None
    assert validate_python_ast("from sys import exit") is not None
    assert validate_python_ast("eval('1+1')") is not None
    assert validate_python_ast("open('secret.txt')") is not None
    assert validate_python_ast("x = ().__class__.__mro__") is not None

    # Valid code passes
    res_ok = runner.run_python(
        "def add(a, b):\n    return a + b\n",
        [{"call": "add(2, 5)", "expected": 7}, {"call": "add(-1, 1)", "expected": 0}],
    )
    assert res_ok.ok is True
    assert res_ok.passed is True

    # Wrong output fails cleanly
    res_wrong = runner.run_python(
        "def add(a, b):\n    return a - b\n",
        [{"call": "add(2, 5)", "expected": 7}],
    )
    assert res_wrong.ok is True
    assert res_wrong.passed is False

    # Infinite loop terminates via timeout
    res_timeout = runner.run_python(
        "def spin():\n    while True:\n        pass\n",
        [{"call": "spin()", "expected": 0}],
    )
    assert res_timeout.passed is False
    assert res_timeout.error is not None and "timed out" in res_timeout.error.lower()


def test_sql_runner_readonly_and_validation() -> None:
    runner = SafeCodeRunner()
    schema = "CREATE TABLE clues (id INT, title TEXT); INSERT INTO clues VALUES (1, 'Seal');"

    ok = runner.run_sql("SELECT title FROM clues", schema, [["Seal"]])
    assert ok.passed is True

    blocked = runner.run_sql("DROP TABLE clues", schema, [])
    assert blocked.passed is False
    assert "SELECT" in (blocked.error or "")

    multi = runner.run_sql("SELECT 1; DROP TABLE clues", schema, [])
    assert multi.passed is False


def test_question_engine_checks_sample_reference_solutions(seeded_db: Database) -> None:
    """Smoke-test MCQ, short answer, Python code_write, debug_code, and SQL queries."""
    loader = LevelLoader()
    repo = SaveManager(seeded_db).questions
    engine = QuestionEngine()

    # Level 1 MCQ & short answer
    l1_qs = loader.load_level_questions(repo, 1)
    assert engine.check_answer(l1_qs[0], "1998").is_correct is True
    assert engine.check_answer(l1_qs[0], "2004").is_correct is False
    assert engine.check_answer(l1_qs[1], "30").is_correct is True

    # Level 2 Python code_write
    l2_qs = loader.load_level_questions(repo, 2)
    ans_py = "def double_num(n):\n    return n * 2\n"
    assert engine.check_answer(l2_qs[2], ans_py).is_correct is True

    # Level 4 SQL query
    l4_qs = loader.load_level_questions(repo, 4)
    sql_ans = "SELECT title FROM clues WHERE is_critical = 1 ORDER BY title ASC"
    assert engine.check_answer(l4_qs[3], sql_ans).is_correct is True

    # Level 6 Python debug_code
    l6_qs = loader.load_level_questions(repo, 6)
    fixed_fn = "def safe_last(items):\n    return items[-1] if items else None\n"
    assert engine.check_answer(l6_qs[2], fixed_fn).is_correct is True


def test_scoring_skip_rules_and_endings(seeded_db: Database) -> None:
    # Scoring checks
    assert calculate_question_points(
        mode=GameMode.LEARNING, is_correct=True, was_skipped=False,
        hints_used=0, time_spent_sec=10, streak_after=1,
    ) == 100
    assert calculate_question_points(
        mode=GameMode.LEARNING, is_correct=True, was_skipped=True,
        hints_used=0, time_spent_sec=10, streak_after=0,
    ) == 0
    assert calculate_question_points(
        mode=GameMode.CHALLENGE, is_correct=True, was_skipped=False,
        hints_used=1, time_spent_sec=20, streak_after=3,
    ) > 120

    # Challenge mode requires 1 real attempt before skipping
    mgr = SaveManager(seeded_db)
    session = GameSession(
        mgr, LevelLoader(), mgr.create_new_game("Sherlock", GameMode.CHALLENGE, slot_number=2)
    )
    allowed, reason = session.can_skip(1, 0)
    assert allowed is False and "attempt" in reason.lower()

    # Wrong answer does NOT unlock digit, then skip becomes allowed once
    session.record_question_result(
        level_id=1, question_id="q01_0", category="Mystery Clue",
        digit_index=0, digit_value="4", submitted_answer="wrong",
        is_correct=False, was_skipped=False, hints_used_on_question=0, time_spent_sec=5,
    )
    assert session.get_box(1).get_state(0) == DigitState.LOCKED
    allowed_after, _ = session.can_skip(1, 0)
    assert allowed_after is True

    # Three endings evaluation
    e_master = evaluate_ending(
        final_accusation="richard", critical_clues_found=8,
        total_solved_questions=70, total_questions_answered=75,
        chapter_5_skipped_count=0, all_treasure_boxes_solved=True,
    )
    assert e_master.ending_id == "master_detective"

    e_truth = evaluate_ending(
        final_accusation="richard", critical_clues_found=7,
        total_solved_questions=50, total_questions_answered=75,
        chapter_5_skipped_count=1, all_treasure_boxes_solved=False,
    )
    assert e_truth.ending_id == "truth_seeker"

    e_hunter = evaluate_ending(
        final_accusation="victor", critical_clues_found=3,
        total_solved_questions=60, total_questions_answered=75,
        chapter_5_skipped_count=0, all_treasure_boxes_solved=True,
    )
    assert e_hunter.ending_id == "treasure_hunter"


def test_achievement_service_and_mystery_box() -> None:
    box = MysteryBox("Test", "Lock")
    box.unlock_solved(0, "1")
    box.unlock_bypassed(1, "2")
    assert box.solved_count == 1
    assert box.bypassed_count == 1
    assert box.is_unlocked is False
    for i in (2, 3, 4):
        box.unlock_solved(i, str(i))
    assert box.is_unlocked is True

    defs = [{"id": "a1", "title": "First", "rule_key": "clues_collected", "threshold": 1}]
    assert len(check_new_achievements(defs, set(), {"clues_collected": 1})) == 1
    assert len(check_new_achievements(defs, {"a1"}, {"clues_collected": 5})) == 0


def test_text_editor_input_and_auto_indent() -> None:
    font = pygame.font.SysFont("consolas", 16)
    editor = TextEditor((0, 0, 400, 120), font, text="", multiline=True)
    for ch in "def f():":
        editor.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": 0, "unicode": ch}))
    editor.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "unicode": ""}))
    editor.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_TAB, "unicode": ""}))
    assert editor.text == "def f():\n        "


def test_all_screens_render_without_errors(seeded_db: Database) -> None:
    from src.screens.chapter_map_screen import ChapterMapScreen
    from src.screens.dashboard_screen import DashboardScreen
    from src.screens.dialogue_screen import DialogueScreen
    from src.screens.ending_screen import EndingScreen
    from src.screens.inventory_journal_screen import InventoryJournalScreen
    from src.screens.main_menu_screen import MainMenuScreen
    from src.screens.puzzle_screen import PuzzleScreen
    from src.screens.room_screen import RoomScreen
    from src.screens.save_load_screen import SaveLoadScreen
    from src.screens.settings_screen import SettingsScreen
    from src.screens.story_intro_screen import StoryIntroScreen

    mgr = SaveManager(seeded_db)
    loader = LevelLoader()
    state = mgr.create_new_game("Tester", GameMode.LEARNING, slot_number=1)
    session = GameSession(mgr, loader, state)
    ctx = GameContext(
        assets=AssetManager(),
        audio=AudioManager(enabled=False),
        screens=ScreenManager(),
        quit_callback=lambda: None,
        save_manager=mgr,
        loader=loader,
        question_engine=QuestionEngine(),
        session=session,
    )
    surface = pygame.Surface(VIRTUAL_SIZE)
    ending = evaluate_ending(
        final_accusation="richard", critical_clues_found=8,
        total_solved_questions=75, total_questions_answered=75,
        chapter_5_skipped_count=0, all_treasure_boxes_solved=True,
    )

    for screen in (
        MainMenuScreen(ctx),
        SettingsScreen(ctx),
        StoryIntroScreen(ctx),
        SaveLoadScreen(ctx, in_game=False),
        ChapterMapScreen(ctx),
        RoomScreen(ctx, 1),
        DialogueScreen(ctx, "richard", 7),
        InventoryJournalScreen(ctx),
        PuzzleScreen(ctx, 1),
        PuzzleScreen(ctx, 2),  # Python code_write
        PuzzleScreen(ctx, 4),  # SQL query
        DashboardScreen(ctx),
        EndingScreen(ctx, ending),
    ):
        screen.on_enter()
        screen.update(0.05)
        screen.draw(surface)
