// Suspect Interrogation & Branching Dialogue screen.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { renderBottomNav, setContent, showToast, state } from "../router.js";

export async function renderDialogueScreen(navigate, { suspectId, levelId = 7 }) {
  const initial = await api.get(`/api/suspects/${suspectId}`);
  let currentNode = initial.node;

  const draw = () => {
    const moodClass =
      currentNode.mood === "defensive"
        ? "chip-danger"
        : currentNode.mood === "guarded"
          ? "chip-challenge"
          : currentNode.mood === "relieved"
            ? "chip-learning"
            : "chip-gold";

    const choicesHtml = currentNode.choices
      .map(
        (c) => `
          <button
            class="btn btn-block ${c.requires_clue && c.unlocked ? "btn-accent" : ""}"
            data-choice-idx="${c.index}"
            ${c.unlocked ? "" : "disabled"}
            style="text-align:left;justify-content:flex-start;"
          >
            ${c.unlocked ? escapeHtml(c.label) : `[LOCKED CLUE] ${escapeHtml(c.label)}`}
          </button>
        `
      )
      .join("");

    setContent(`
      <main class="screen has-bottom-nav">
        <div class="container">
          <div class="page-header">
            <h1 class="page-title">${escapeHtml(currentNode.name)}</h1>
            <button class="btn btn-sm" id="btn-leave">Back to Room</button>
          </div>

          <div class="dialogue-layout">
            <div class="panel portrait-box">
              <img class="portrait-img" src="${escapeHtml(currentNode.portrait_url)}" alt="${escapeHtml(currentNode.name)}">
              <div style="font-size:12px;color:var(--text-muted);text-align:center;">
                ${escapeHtml(currentNode.role)}
              </div>
              <span class="chip ${moodClass}">MOOD: ${escapeHtml(currentNode.mood.toUpperCase())}</span>
            </div>

            <div class="panel">
              <p class="dialogue-text">&ldquo;${escapeHtml(currentNode.text)}&rdquo;</p>
              <hr style="border:none;border-top:1px solid var(--border);margin:18px 0 14px;">
              <div style="display:flex;flex-direction:column;gap:10px;">
                ${choicesHtml}
              </div>
            </div>
          </div>
        </div>
      </main>
    `);

    document.getElementById("app").appendChild(renderBottomNav("room", navigate));

    document.getElementById("btn-leave").addEventListener("click", () => {
      audio.playSfx("click");
      navigate("room", { levelId });
    });

    document.querySelectorAll("[data-choice-idx]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const idx = Number(btn.dataset.choiceIdx);
        try {
          const res = await api.post(`/api/suspects/${suspectId}/choose`, {
            node_id: currentNode.node_id,
            choice_index: idx,
            level_id: levelId,
          });
          state.hud = res.hud;
          if (res.clue_granted) {
            audio.playSfx("clue");
            showToast(`Journal Updated: ${res.clue_granted} (+25 pts)`);
          } else {
            audio.playSfx("click");
          }
          if (res.closed) {
            navigate("room", { levelId });
          } else {
            currentNode = res.node;
            draw();
          }
        } catch (err) {
          audio.playSfx("error");
          showToast(err.message);
        }
      });
    });
  };

  draw();
}
