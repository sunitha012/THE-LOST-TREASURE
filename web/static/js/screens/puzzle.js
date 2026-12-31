// Five-Digit Mystery Box Puzzle screen with Android Python/SQL quick-insert toolbar.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import {
  renderBottomNav,
  setContent,
  showModal,
  showToast,
  state,
} from "../router.js";

const PYTHON_SYMBOLS = [
  ["Tab", "    "],
  [":", ":"],
  ["()", "()"],
  ["[]", "[]"],
  ["=", " = "],
  ["ret", "return "],
  ["if", "if "],
  ["for", "for x in "],
];

const SQL_SYMBOLS = [
  ["SELECT", "SELECT "],
  ["FROM", "FROM "],
  ["WHERE", "WHERE "],
  ["GROUP", "GROUP BY "],
  ["ORDER", "ORDER BY "],
  ["LIMIT", "LIMIT 1"],
  ["=", " = "],
];

export async function renderPuzzleScreen(navigate, { levelId = 1 } = {}) {
  const initial = await api.get(`/api/levels/${levelId}/puzzle`);
  let puzzle = initial.puzzle;
  state.hud = initial.hud;
  state.activeLevelId = levelId;

  let activeIdx = puzzle.digits.findIndex((d) => d.state === "locked");
  if (activeIdx < 0) activeIdx = 0;

  let selectedOption = "";
  let draftAnswer = puzzle.questions[activeIdx]?.starter_code || "";
  let hintText = "";
  let hintsUsedOnQ = 0;
  let feedback = null; // { kind, text }
  let qElapsedSec = 0;
  let timerId = null;

  const stopTimer = () => {
    if (timerId !== null) {
      clearInterval(timerId);
      timerId = null;
    }
  };

  const startTimer = () => {
    stopTimer();
    if (!puzzle.time_limit_seconds) return;
    if (puzzle.digits[activeIdx]?.state !== "locked") return;
    timerId = setInterval(() => {
      qElapsedSec += 1;
      const chip = document.getElementById("q-timer-chip");
      if (chip) {
        const left = Math.max(0, puzzle.time_limit_seconds - qElapsedSec);
        chip.textContent = `TIME: ${left}s`;
        chip.className = `chip ${left <= 20 ? "chip-danger" : "chip-challenge"}`;
      }
    }, 1000);
    state.lastTimerCleanup = stopTimer;
  };

  const selectSlot = (idx) => {
    activeIdx = idx;
    const q = puzzle.questions[activeIdx];
    selectedOption = "";
    draftAnswer = q.starter_code || "";
    hintText = "";
    hintsUsedOnQ = 0;
    qElapsedSec = 0;
    const st = puzzle.digits[idx].state;
    if (st === "solved") {
      feedback = {
        kind: "ok",
        text: `Digit ${puzzle.digits[idx].digit} SOLVED. ${q.explanation || ""}`,
      };
    } else if (st === "bypassed") {
      feedback = {
        kind: "amber",
        text: `Digit ${puzzle.digits[idx].digit} BYPASSED (Skip & Learn). ${q.explanation || ""}`,
      };
    } else {
      feedback = null;
    }
    draw();
  };

  const afterCompletionCheck = (res) => {
    if (!res.level_completed && !puzzle.is_unlocked) {
      const nextLocked = puzzle.digits.findIndex((d) => d.state === "locked");
      if (nextLocked >= 0) selectSlot(nextLocked);
      else draw();
      return;
    }
    stopTimer();
    audio.playSfx("complete");
    if (puzzle.is_finale || levelId === 15) {
      navigate("ending");
      return;
    }
    showModal({
      title: `Mystery Box Unlocked — Level ${levelId} Complete!`,
      message: `${puzzle.completion_text}\n\nLevel completion bonus: +200 pts.`,
      secondaryLabel: "Chapter Map",
      onSecondary: () => navigate("map"),
      primaryLabel: res.next_level_id ? `Next: Level ${res.next_level_id}` : "Chapter Map",
      onPrimary: () =>
        res.next_level_id
          ? navigate("room", { levelId: res.next_level_id })
          : navigate("map"),
    });
  };

  const draw = () => {
    const q = puzzle.questions[activeIdx];
    const dState = puzzle.digits[activeIdx].state;
    const isLocked = dState === "locked";
    const isSql = q.format === "sql_query";
    const symbols = isSql ? SQL_SYMBOLS : PYTHON_SYMBOLS;

    const dialsHtml = puzzle.digits
      .map(
        (d) => `
          <button
            class="dial ${d.state} ${d.index === activeIdx ? "active" : ""}"
            data-dial-idx="${d.index}"
          >
            <span class="dial-num">${escapeHtml(d.digit)}</span>
            <span class="dial-lbl">Q${d.index + 1}</span>
          </button>
        `
      )
      .join("");

    let inputHtml = "";
    if (q.options && q.options.length > 0) {
      inputHtml = `
        <div class="options-grid">
          ${q.options
            .map(
              (opt) => `
                <button
                  class="btn ${selectedOption === opt ? "btn-accent" : ""}"
                  data-opt="${escapeHtml(opt)}"
                  ${isLocked ? "" : "disabled"}
                >${escapeHtml(opt)}</button>
              `
            )
            .join("")}
        </div>
      `;
    } else if (q.is_text_editor) {
      inputHtml = `
        <textarea
          id="code-input"
          class="code-textarea"
          spellcheck="false"
          autocapitalize="off"
          autocomplete="off"
          ${isLocked ? "" : "readonly"}
        >${escapeHtml(draftAnswer)}</textarea>
        <div class="code-toolbar" aria-label="Quick code symbols">
          ${symbols
            .map(
              ([label, insert]) =>
                `<button type="button" class="tool-key" data-insert="${escapeHtml(insert)}">${escapeHtml(label)}</button>`
            )
            .join("")}
        </div>
      `;
    } else {
      inputHtml = `
        <input
          id="short-input"
          class="text-input"
          placeholder="Type your answer..."
          value="${escapeHtml(draftAnswer)}"
          ${isLocked ? "" : "readonly"}
          style="margin:12px 0;"
        >
      `;
    }

    const hintMeta =
      puzzle.max_hints_level === null
        ? "Hints: unlimited"
        : `Hints: ${puzzle.hints_used_level}/${puzzle.max_hints_level}`;

    setContent(`
      <main class="screen has-bottom-nav">
        <div class="container">
          <div class="page-header" style="margin-bottom:8px;">
            <h1 class="page-title" style="font-size:22px;">${escapeHtml(puzzle.box_title)}</h1>
            <div style="display:flex;gap:8px;align-items:center;">
              ${
                puzzle.time_limit_seconds && isLocked
                  ? `<span id="q-timer-chip" class="chip chip-challenge">TIME: ${Math.max(0, puzzle.time_limit_seconds - qElapsedSec)}s</span>`
                  : ""
              }
              <button class="btn btn-sm" id="btn-room-back">Room</button>
            </div>
          </div>

          <div class="dials-bar">${dialsHtml}</div>

          <div class="panel">
            <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
              <span class="eyebrow" style="color:var(--gold);">
                DIGIT ${activeIdx + 1}/5 &bull; ${escapeHtml(q.category)} &bull; ${escapeHtml(q.format.replaceAll("_", " "))} &bull; TIER ${q.difficulty}/5
              </span>
              <span class="eyebrow">${hintMeta}</span>
            </div>

            <div style="font-size:17px;font-weight:600;margin-bottom:8px;">
              ${escapeHtml(q.prompt)}
            </div>

            ${q.code ? `<pre class="code-snippet">${escapeHtml(q.code)}</pre>` : ""}

            ${inputHtml}

            ${hintText ? `<div class="feedback-banner feedback-hint"><strong>HINT:</strong> ${escapeHtml(hintText)}</div>` : ""}
            ${feedback ? `<div class="feedback-banner feedback-${feedback.kind}">${escapeHtml(feedback.text)}</div>` : ""}

            <div class="btn-row" style="margin-top:16px;">
              <button class="btn btn-sm" id="btn-hint" ${isLocked ? "" : "disabled"}>Hint</button>
              <button class="btn btn-sm btn-amber" id="btn-skip" ${isLocked ? "" : "disabled"}>Skip &amp; Learn</button>
              <button class="btn btn-accent" id="btn-submit" ${isLocked ? "" : ""}>
                ${isLocked ? "Run & Submit" : "Next / Finish"}
              </button>
            </div>
          </div>
        </div>
      </main>
    `);

    document.getElementById("app").appendChild(renderBottomNav("room", navigate));
    startTimer();

    document.getElementById("btn-room-back").addEventListener("click", () => {
      stopTimer();
      audio.playSfx("click");
      navigate("room", { levelId });
    });

    document.querySelectorAll("[data-dial-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        audio.playSfx("click");
        selectSlot(Number(btn.dataset.dialIdx));
      });
    });

    document.querySelectorAll("[data-opt]").forEach((btn) => {
      btn.addEventListener("click", () => {
        audio.playSfx("click");
        selectedOption = btn.dataset.opt;
        document.querySelectorAll("[data-opt]").forEach((b) => {
          b.classList.toggle("btn-accent", b.dataset.opt === selectedOption);
        });
      });
    });

    const codeInput = document.getElementById("code-input");
    if (codeInput) {
      codeInput.addEventListener("input", () => {
        draftAnswer = codeInput.value;
      });
      document.querySelectorAll("[data-insert]").forEach((key) => {
        key.addEventListener("click", () => {
          const ins = key.dataset.insert;
          const start = codeInput.selectionStart ?? codeInput.value.length;
          const end = codeInput.selectionEnd ?? codeInput.value.length;
          codeInput.value =
            codeInput.value.slice(0, start) + ins + codeInput.value.slice(end);
          draftAnswer = codeInput.value;
          codeInput.focus();
          const pos = start + ins.length;
          codeInput.setSelectionRange(pos, pos);
        });
      });
    }

    const shortInput = document.getElementById("short-input");
    if (shortInput) {
      shortInput.addEventListener("input", () => {
        draftAnswer = shortInput.value;
      });
    }

    document.getElementById("btn-hint").addEventListener("click", async () => {
      try {
        const res = await api.post(`/api/levels/${levelId}/puzzle/${activeIdx}/hint`);
        hintText = res.hint;
        hintsUsedOnQ += 1;
        puzzle.hints_used_level = res.hints_used_level;
        state.hud = res.hud;
        audio.playSfx("click");
        draw();
      } catch (err) {
        audio.playSfx("error");
        feedback = { kind: "error", text: err.message };
        draw();
      }
    });

    document.getElementById("btn-skip").addEventListener("click", async () => {
      try {
        const res = await api.post(`/api/levels/${levelId}/puzzle/${activeIdx}/skip`, {
          time_spent_sec: qElapsedSec,
          hints_used: hintsUsedOnQ,
        });
        puzzle = res.puzzle;
        state.hud = res.hud;
        stopTimer();
        audio.playSfx("skip");
        showModal({
          title: "Skipped — Learn the Solution",
          message: `Digit ${res.digit} bypassed (0 pts).\n\nAnswer: ${res.answer}\n\n${res.explanation}`,
          primaryLabel: "Continue",
          onPrimary: () => afterCompletionCheck(res),
        });
      } catch (err) {
        audio.playSfx("error");
        feedback = { kind: "error", text: err.message };
        draw();
      }
    });

    document.getElementById("btn-submit").addEventListener("click", async () => {
      if (!isLocked) {
        afterCompletionCheck({ level_completed: puzzle.is_unlocked, next_level_id: levelId < 15 ? levelId + 1 : null });
        return;
      }
      const submission = q.options && q.options.length > 0 ? selectedOption : draftAnswer;
      const submitBtn = document.getElementById("btn-submit");
      submitBtn.disabled = true;
      submitBtn.textContent = "Checking...";
      try {
        const res = await api.post(`/api/levels/${levelId}/puzzle/${activeIdx}/submit`, {
          answer: submission,
          time_spent_sec: qElapsedSec,
          hints_used: hintsUsedOnQ,
        });
        puzzle = res.puzzle;
        state.hud = res.hud;
        if (res.is_correct) {
          stopTimer();
          audio.playSfx("unlock");
          const badgeLine =
            res.achievements_unlocked && res.achievements_unlocked.length
              ? `\n\nAchievement Unlocked: ${res.achievements_unlocked.join(", ")}`
              : "";
          showModal({
            title: `Digit ${res.digit} Unlocked! (+${res.points_awarded} pts)`,
            message: `${res.feedback}\n\n${res.explanation}${badgeLine}`,
            primaryLabel: "Continue",
            onPrimary: () => afterCompletionCheck(res),
          });
        } else {
          audio.playSfx("error");
          feedback = { kind: "error", text: res.feedback };
          draw();
        }
      } catch (err) {
        audio.playSfx("error");
        showToast(err.message);
        draw();
      }
    });
  };

  draw();
}
