"""Evaluates which of the 3 endings the player earned in Chapter 5."""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import MASTER_DETECTIVE_MIN_SOLVED_RATIO


@dataclass(frozen=True)
class EndingResult:
    """Narrative ending outcome displayed on the EndingScreen."""

    ending_id: str  # "master_detective" | "truth_seeker" | "treasure_hunter"
    title: str
    tagline: str
    summary: str
    verdict_note: str


def evaluate_ending(
    *,
    final_accusation: str | None,
    critical_clues_found: int,
    total_solved_questions: int,
    total_questions_answered: int,
    chapter_5_skipped_count: int,
    all_treasure_boxes_solved: bool,
) -> EndingResult:
    """Determine the player's ending from clues, accusation, and mastery."""
    accused_right = (final_accusation or "").lower() == "richard"
    has_strong_truth = accused_right and critical_clues_found >= 6
    solved_ratio = (
        total_solved_questions / total_questions_answered
        if total_questions_answered > 0
        else 0.0
    )

    if (
        has_strong_truth
        and all_treasure_boxes_solved
        and chapter_5_skipped_count == 0
        and solved_ratio >= MASTER_DETECTIVE_MIN_SOLVED_RATIO
    ):
        return EndingResult(
            ending_id="master_detective",
            title="Master Detective",
            tagline="The Crown & The Truth — Both Restored",
            summary=(
                "With Alexander's 2023 confession, Richard's forged ledger, and the "
                "complete Heart of the Kingdom in your hands, you expose the Meridian "
                "Syndicate and clear Victor Hale's name after 28 long years.\n\n"
                "Eleanor closes the Blackwood Archive at peace, knowing Alexander's "
                "final riddle was solved by someone worthy of both his treasure and his truth."
            ),
            verdict_note="Correctly accused Richard Vance • Zero Chapter 5 skips • ≥80% solved!",
        )

    if has_strong_truth:
        return EndingResult(
            ending_id="truth_seeker",
            title="Truth Seeker",
            tagline="Justice Served — Though Secrets Remain",
            summary=(
                "You proved beyond doubt that Richard Vance sabotaged the 1998 beacon "
                "and cleared Victor Hale's 28-year silence. Alexander's true fate is "
                "finally known to history.\n\n"
                "Yet a few cipher locks in the final vaults were left bypassed — leaving "
                "some of the Heart's ancient holdings waiting for a sharper second run."
            ),
            verdict_note=(
                "Correctly accused Richard Vance • Replay bypassed locks for Master Detective!"
            ),
        )

    wrong_target = (final_accusation or "no one").title()
    return EndingResult(
        ending_id="treasure_hunter",
        title="Treasure Hunter",
        tagline="Sapphire Claimed — Truth Still Shadowed",
        summary=(
            "You stand before the gleaming Heart of the Kingdom reliquary, a legend "
            "recovered after nearly three decades.\n\n"
            f"However, your final accusation pointed toward {wrong_target} — or key "
            "evidence was missed along the way. Richard Vance slips quietly into the "
            "fog while Alexander's real confession waits to be uncovered on a replay."
        ),
        verdict_note="Revisit Chapter 2–5 clues and accuse the true saboteur for a better ending!",
    )
