// Redesigned Modern 2D Point-and-Click Mystery Room Exploration
// Features illustrated rooms, twinkling hotspots, 5-subject question modals,
// 5-slot golden letter tray, and manual 5-letter Secret Safe unlocking animation.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { runPythonInBrowser } from "../pyodide_runner.js";
import {
  closeModal,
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

export async function renderRoomScreen(navigate, { levelId = 1 } = {}) {
  const res = await api.get(`/api/v2/rooms/${levelId}`);
  let room = res.room;
  state.hud = res.hud;
  state.activeLevelId = room.level_id;
  let drawerOpen = false;
  let activeTimer = null;

  const stopTimer = () => {
    if (activeTimer !== null) {
      clearInterval(activeTimer);
      activeTimer = null;
    }
  };
  state.lastTimerCleanup = stopTimer;

  const renderLetterTray = () =>
    room.letters
      .map((l) => {
        const cls = l.unlocked ? (l.skipped ? "filled skipped" : "filled") : "";
        return `<div class="letter-slot ${cls}" title="${escapeHtml(l.subject)}">${l.unlocked ? escapeHtml(l.letter) : ""}</div>`;
      })
      .join("");

  const drawScene = () => {
    const pinsHtml = room.objects
      .map((o) => {
        const pinCls = `adv-pin kind-${o.kind} ${o.completed ? "done" : ""}`;
        const label =
          o.kind === "question" && o.letter_revealed
            ? `${o.label} [${o.letter_revealed}]`
            : o.completed && o.kind !== "safe"
              ? `${o.label} [OK]`
              : o.kind === "safe"
                ? o.completed
                  ? `${o.label} [OPEN]`
                  : `${o.label} [LOCKED]`
                : o.label;
        return `
          <button
            class="adv-hotspot"
            data-obj-id="${escapeHtml(o.id)}"
            aria-label="${escapeHtml(o.label)}"
            style="left:${o.rect_pct.left}%;top:${o.rect_pct.top}%;width:${o.rect_pct.width}%;height:${o.rect_pct.height}%;"
          >
            <span class="${pinCls}"></span>
            <span class="adv-pin-label">${escapeHtml(label)}</span>
          </button>
        `;
      })
      .join("");

    const drawerHtml = drawerOpen
      ? `
        <div class="object-drawer">
          ${room.objects
            .map((o) => {
              const badge =
                o.kind === "question"
                  ? o.letter_revealed
                    ? `[${o.letter_revealed}]`
                    : "[?]"
                  : o.kind === "safe"
                    ? o.completed
                      ? "OPEN"
                      : "SAFE"
                    : o.completed
                      ? "OK"
                      : "";
              return `
                <button class="obj-chip-btn kind-${o.kind} ${o.completed ? "done" : ""}" data-obj-id="${escapeHtml(o.id)}">
                  <span>${escapeHtml(o.label)}</span>
                  <span style="font-family:var(--font-mono);font-size:11px;color:var(--gold);">${escapeHtml(badge)}</span>
                </button>
              `;
            })
            .join("")}
        </div>
      `
      : "";

    setContent(`
      <main class="screen adv-screen has-bottom-nav">
        <div class="adv-wrap">
          <header class="adv-topbar">
            <div class="adv-title-group">
              <span class="adv-chapter">Ch ${room.chapter_id}: ${escapeHtml(room.chapter_title)} &bull; Lv ${room.level_id}/15</span>
              <span class="adv-room-title">${escapeHtml(room.title)}</span>
            </div>

            <div class="letter-tray" aria-label="Collected password letters">
              ${renderLetterTray()}
            </div>
          </header>

          <section class="adv-stage" aria-label="${escapeHtml(room.title)} interactive scene">
            <img class="adv-stage-img" src="${escapeHtml(room.background_url)}" alt="${escapeHtml(room.title)}">
            <div class="adv-lamp-glow" aria-hidden="true"></div>
            ${pinsHtml}
          </section>

          <div class="adv-footer-bar">
            <div class="adv-objective">
              <strong>OBJECTIVE (${room.letters_collected}/5 LETTERS):</strong>
              ${escapeHtml(
                room.safe_unlocked
                  ? room.completion_text
                  : room.letters_collected === 5
                    ? `All 5 letters found! Discover & open the ${room.safe_title} to enter the password.`
                    : room.objective_text
              )}
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="btn btn-sm" id="btn-toggle-drawer">${drawerOpen ? "Hide Objects" : `Objects (${room.objects.length})`}</button>
              ${
                room.safe_unlocked && room.next_level_id
                  ? `<button class="btn btn-sm btn-emerald" id="btn-next-room">Enter Lv ${room.next_level_id} →</button>`
                  : room.safe_unlocked && room.is_finale
                    ? `<button class="btn btn-sm btn-accent" id="btn-view-ending">Reveal Ending →</button>`
                    : `<button class="btn btn-sm btn-accent" id="btn-open-safe-shortcut">Enter Password</button>`
              }
            </div>
          </div>

          ${drawerHtml}
        </div>
      </main>
    `);

    document.getElementById("app").appendChild(renderBottomNav("room", navigate));

    document.querySelectorAll("[data-obj-id]").forEach((btn) => {
      btn.addEventListener("click", () => handleInteract(btn.dataset.objId));
    });

    document.getElementById("btn-toggle-drawer").addEventListener("click", () => {
      audio.playSfx("click");
      drawerOpen = !drawerOpen;
      drawScene();
    });

    const nextBtn = document.getElementById("btn-next-room");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        audio.playSfx("click");
        navigate("room", { levelId: room.next_level_id });
      });
    }

    const endBtn = document.getElementById("btn-view-ending");
    if (endBtn) {
      endBtn.addEventListener("click", () => {
        audio.playSfx("complete");
        navigate("ending");
      });
    }

    const safeShortcut = document.getElementById("btn-open-safe-shortcut");
    if (safeShortcut) {
      safeShortcut.addEventListener("click", () => {
        const safeObj = room.objects.find((o) => o.kind === "safe");
        if (safeObj) handleInteract(safeObj.id);
      });
    }
  };

  const openQuestionModal = (payload) => {
    const q = payload.question;
    let selectedOpt = "";
    let draft = q.starter_code || "";
    let hintText = "";
    let hintsUsed = 0;
    let elapsed = 0;
    let fb = payload.already_solved
      ? { kind: "ok", text: `Letter '${q.letter}' already collected! ${q.explanation || ""}` }
      : null;

    const root = document.getElementById("modal-root");
    const isLocked = !payload.already_solved;
    const isChallenge = state.hud?.mode === "challenge";
    const timeLimit = isChallenge ? 120 : null;

    stopTimer();
    const renderQ = () => {
      const symbols = q.format === "sql_query" ? SQL_SYMBOLS : PYTHON_SYMBOLS;
      const inputHtml =
        q.options && q.options.length
          ? `<div class="options-grid">
               ${q.options
                 .map(
                   (opt) =>
                     `<button class="btn btn-sm ${selectedOpt === opt ? "btn-accent" : ""}" data-q-opt="${escapeHtml(opt)}" ${isLocked ? "" : "disabled"}>${escapeHtml(opt)}</button>`
                 )
                 .join("")}
             </div>`
          : q.is_code_editor
            ? `<textarea id="q-code-area" class="code-textarea" spellcheck="false" autocapitalize="off" ${isLocked ? "" : "readonly"}>${escapeHtml(draft)}</textarea>
               <div class="code-toolbar">
                 ${symbols.map(([lbl, ins]) => `<button type="button" class="tool-key" data-q-ins="${escapeHtml(ins)}">${escapeHtml(lbl)}</button>`).join("")}
               </div>`
            : `<input id="q-short-input" class="text-input" placeholder="Type your answer..." value="${escapeHtml(draft)}" ${isLocked ? "" : "readonly"} style="margin:10px 0;">`;

      root.innerHTML = `
        <div class="modal-backdrop" role="dialog" aria-modal="true">
          <div class="modal-card" style="width:min(620px,100%);text-align:left;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
              <span class="chip chip-gold">${escapeHtml(q.subject)} • Tier ${q.difficulty}/5</span>
              ${
                timeLimit && isLocked
                  ? `<span id="m-timer" class="chip chip-challenge">${Math.max(0, timeLimit - elapsed)}s</span>`
                  : `<span class="chip">${escapeHtml(payload.object_label)}</span>`
              }
            </div>
            <p style="font-size:13px;color:var(--text-muted);font-style:italic;margin:4px 0 10px;">
              ${escapeHtml(payload.flavor_text)}
            </p>
            <div style="font-size:16px;font-weight:700;margin-bottom:8px;">${escapeHtml(q.prompt)}</div>
            ${q.code ? `<pre class="code-snippet">${escapeHtml(q.code)}</pre>` : ""}
            ${inputHtml}
            ${hintText ? `<div class="feedback-banner feedback-hint"><strong>HINT:</strong> ${escapeHtml(hintText)}</div>` : ""}
            ${fb ? `<div class="feedback-banner feedback-${fb.kind}">${escapeHtml(fb.text)}</div>` : ""}
            <div class="btn-row" style="margin-top:14px;">
              <button class="btn btn-sm" id="q-close">Close</button>
              ${
                isLocked
                  ? `<button class="btn btn-sm" id="q-hint">Hint</button>
                     <button class="btn btn-sm btn-amber" id="q-skip">Skip &amp; Learn</button>
                     <button class="btn btn-sm btn-accent" id="q-submit">Submit</button>`
                  : ""
              }
            </div>
          </div>
        </div>
      `;

      document.getElementById("q-close").addEventListener("click", () => {
        stopTimer();
        closeModal();
      });

      root.querySelectorAll("[data-q-opt]").forEach((b) => {
        b.addEventListener("click", () => {
          audio.playSfx("click");
          selectedOpt = b.dataset.qOpt;
          root.querySelectorAll("[data-q-opt]").forEach((el) => {
            el.classList.toggle("btn-accent", el.dataset.qOpt === selectedOpt);
          });
        });
      });

      const codeArea = document.getElementById("q-code-area");
      if (codeArea) {
        codeArea.addEventListener("input", () => (draft = codeArea.value));
        root.querySelectorAll("[data-q-ins]").forEach((k) => {
          k.addEventListener("click", () => {
            const ins = k.dataset.qIns;
            const st = codeArea.selectionStart ?? codeArea.value.length;
            const en = codeArea.selectionEnd ?? codeArea.value.length;
            codeArea.value = codeArea.value.slice(0, st) + ins + codeArea.value.slice(en);
            draft = codeArea.value;
            codeArea.focus();
            codeArea.setSelectionRange(st + ins.length, st + ins.length);
          });
        });
      }

      const shortIn = document.getElementById("q-short-input");
      if (shortIn) shortIn.addEventListener("input", () => (draft = shortIn.value));

      const hintBtn = document.getElementById("q-hint");
      if (hintBtn) {
        hintBtn.addEventListener("click", async () => {
          try {
            const h = await api.post(`/api/v2/rooms/${room.level_id}/question/${q.letter_index}/hint`);
            hintText = h.hint;
            hintsUsed += 1;
            state.hud = h.hud;
            audio.playSfx("click");
            renderQ();
          } catch (err) {
            audio.playSfx("error");
            fb = { kind: "error", text: err.message };
            renderQ();
          }
        });
      }

      const skipBtn = document.getElementById("q-skip");
      if (skipBtn) {
        skipBtn.addEventListener("click", async () => {
          try {
            const sr = await api.post(`/api/v2/rooms/${room.level_id}/question/${q.letter_index}/skip`);
            stopTimer();
            room = sr.room;
            state.hud = sr.hud;
            audio.playSfx("skip");
            showLetterRevealModal(sr.letter, sr.letter_index, `Bypassed (0 pts) — Answer: ${sr.answer}\n\n${sr.explanation}`);
          } catch (err) {
            audio.playSfx("error");
            fb = { kind: "error", text: err.message };
            renderQ();
          }
        });
      }

      const subBtn = document.getElementById("q-submit");
      if (subBtn) {
        subBtn.addEventListener("click", async () => {
          const val = q.options && q.options.length ? selectedOpt : draft;
          subBtn.disabled = true;
          subBtn.textContent = q.run_in_browser ? "Running in browser..." : "Checking...";
          try {
            const payloadBody = {
              answer: val,
              time_spent_sec: elapsed,
              hints_used: hintsUsed,
            };
            if (q.run_in_browser && q.test_cases) {
              const pyRes = await runPythonInBrowser(val, q.test_cases);
              payloadBody.client_pyodide_passed = pyRes.passed;
              payloadBody.client_pyodide_error = pyRes.error || "";
            }
            const sr = await api.post(
              `/api/v2/rooms/${room.level_id}/question/${q.letter_index}/submit`,
              payloadBody
            );
            room = sr.room;
            state.hud = sr.hud;
            if (sr.is_correct) {
              stopTimer();
              audio.playSfx("unlock");
              showLetterRevealModal(sr.letter, sr.letter_index, `+${sr.points_awarded} pts!\n\n${sr.explanation}`);
            } else {
              audio.playSfx("error");
              fb = { kind: "error", text: sr.feedback };
              renderQ();
            }
          } catch (err) {
            audio.playSfx("error");
            fb = { kind: "error", text: err.message };
            renderQ();
          }
        });
      }
    };

    renderQ();
    if (timeLimit && isLocked) {
      activeTimer = setInterval(() => {
        elapsed += 1;
        const m = document.getElementById("m-timer");
        if (m) {
          const left = Math.max(0, timeLimit - elapsed);
          m.textContent = `${left}s`;
          m.className = `chip ${left <= 20 ? "chip-danger" : "chip-challenge"}`;
        }
      }, 1000);
    }
  };

  const showLetterRevealModal = (letter, slotIndex, desc) => {
    const root = document.getElementById("modal-root");
    root.innerHTML = `
      <div class="modal-backdrop" role="dialog" aria-modal="true">
        <div class="modal-card">
          <div class="eyebrow" style="color:var(--gold);">SECRET LETTER REVEALED • SLOT ${slotIndex + 1}/5</div>
          <div class="big-letter-badge">${escapeHtml(letter)}</div>
          <h2 class="modal-title" style="font-size:20px;">Letter Added to Inventory!</h2>
          <div class="modal-body">${escapeHtml(desc)}</div>
          <button class="btn btn-accent btn-block" id="btn-keep-letter">Keep Investigating</button>
        </div>
      </div>
    `;
    document.getElementById("btn-keep-letter").addEventListener("click", () => {
      audio.playSfx("click");
      closeModal();
      drawScene();
      if (room.letters_collected === 5 && !room.safe_unlocked) {
        showToast(`All 5 letters collected! Now open the ${room.safe_title}!`, 4000);
      }
    });
  };

  const openSafeModal = () => {
    const root = document.getElementById("modal-root");
    const collected = room.letters.filter((l) => l.unlocked).map((l) => l.letter);
    let errorMsg = "";

    const renderSafe = (extraClass = "") => {
      const pills = collected.length
        ? collected.map((ch) => `<span class="clue-letter-pill">${escapeHtml(ch)}</span>`).join("")
        : `<span style="font-size:12px;color:var(--text-muted);">Solve the 5 room questions to gather letters.</span>`;

      root.innerHTML = `
        <div class="modal-backdrop" role="dialog" aria-modal="true">
          <div class="safe-modal-card ${extraClass}" id="safe-card">
            <div class="eyebrow" style="color:var(--gold);">FIVE-LETTER MECHANISM</div>
            <h2 class="modal-title" style="margin-top:6px;">${escapeHtml(room.safe_title)}</h2>
            <p style="font-size:13px;color:var(--text-muted);margin:0 0 8px;">
              Enter the 5-letter password to unlock this secret compartment.
            </p>
            <div class="collected-letters-hint">${pills}</div>
            <div class="safe-dials-row">
              ${[0, 1, 2, 3, 4]
                .map(
                  (i) =>
                    `<input class="safe-dial-input" data-dial="${i}" maxlength="1" inputmode="text" autocapitalize="characters" aria-label="Password letter ${i + 1}">`
                )
                .join("")}
            </div>
            ${errorMsg ? `<div class="feedback-banner feedback-error">${escapeHtml(errorMsg)}</div>` : ""}
            <div class="btn-row" style="margin-top:14px;">
              <button class="btn" id="safe-cancel">Back</button>
              <button class="btn btn-accent" id="safe-unlock-btn">Unlock Safe</button>
            </div>
          </div>
        </div>
      `;

      const inputs = Array.from(root.querySelectorAll(".safe-dial-input"));
      if (inputs[0]) inputs[0].focus();
      inputs.forEach((inp, idx) => {
        inp.addEventListener("input", () => {
          inp.value = inp.value.replace(/[^a-zA-Z]/g, "").toUpperCase();
          if (inp.value && idx < 4) inputs[idx + 1].focus();
        });
        inp.addEventListener("keydown", (e) => {
          if (e.key === "Backspace" && !inp.value && idx > 0) inputs[idx - 1].focus();
          if (e.key === "Enter") document.getElementById("safe-unlock-btn").click();
        });
      });

      document.getElementById("safe-cancel").addEventListener("click", () => {
        audio.playSfx("click");
        closeModal();
      });

      document.getElementById("safe-unlock-btn").addEventListener("click", async () => {
        const password = inputs.map((i) => i.value.trim().toUpperCase()).join("");
        try {
          const sr = await api.post(`/api/v2/rooms/${room.level_id}/unlock-safe`, { password });
          room = sr.room;
          if (sr.hud) state.hud = sr.hud;
          if (!sr.unlocked) {
            audio.playSfx("error");
            errorMsg = sr.message;
            renderSafe("shake");
            return;
          }
          // Animated golden unlock celebration!
          audio.playSfx("complete");
          const card = document.getElementById("safe-card");
          if (card) card.classList.add("unlocked");
          setTimeout(() => {
            drawScene();
            showModal({
              title: `${sr.safe_title} Unlocked!`,
              message: `${sr.completion_text}${sr.bonus_points ? `\n\n[+${sr.bonus_points} Bonus Points!]` : ""}`,
              secondaryLabel: sr.is_finale ? "Stay in Room" : "Chapter Map",
              onSecondary: () => {
                if (sr.is_finale) drawScene();
                else navigate("map");
              },
              primaryLabel: sr.is_finale ? "Reveal Ending!" : `Enter Level ${sr.next_level_id}`,
              onPrimary: () =>
                sr.is_finale
                  ? navigate("ending")
                  : navigate("room", { levelId: sr.next_level_id }),
            });
          }, 680);
        } catch (err) {
          audio.playSfx("error");
          errorMsg = err.message;
          renderSafe("shake");
        }
      });
    };

    renderSafe();
  };

  const handleInteract = async (objectId) => {
    try {
      const res = await api.post(`/api/v2/rooms/${room.level_id}/interact`, {
        object_id: objectId,
      });
      room = res.room;
      state.hud = res.hud;

      if (res.action === "open_suspect") {
        audio.playSfx("click");
        navigate("dialogue", { suspectId: res.suspect_id, levelId: room.level_id });
        return;
      }
      if (res.action === "open_question") {
        audio.playSfx("click");
        openQuestionModal(res);
        return;
      }
      if (res.action === "open_safe") {
        audio.playSfx("click");
        if (res.safe_unlocked) {
          showModal({
            title: `${res.title} (Already Unlocked)`,
            message: room.completion_text,
            primaryLabel: room.is_finale ? "Reveal Ending" : room.next_level_id ? `Go to Level ${room.next_level_id}` : "Close",
            onPrimary: () => {
              if (room.is_finale) navigate("ending");
              else if (room.next_level_id) navigate("room", { levelId: room.next_level_id });
            },
          });
        } else {
          openSafeModal();
        }
        return;
      }

      if (res.action === "clue" || res.action === "item" || res.action === "decision") {
        audio.playSfx("clue");
      } else {
        audio.playSfx("click");
      }
      let msg = res.message;
      if (res.is_new && res.points_awarded > 0) {
        msg += `\n\n[Added to Journal/Inventory • +${res.points_awarded} pts]`;
      } else if (res.action === "decision") {
        msg += `\n\n[Decision recorded in your case file.]`;
      }
      showModal({
        title: res.title,
        message: msg,
        primaryLabel: "Continue",
        onPrimary: drawScene,
      });
    } catch (err) {
      audio.playSfx("error");
      showToast(err.message);
    }
  };

  drawScene();
}
