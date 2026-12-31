// Save Slots & New Game screen (3 independent per-device SQLite slots).

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { renderBottomNav, setContent, showToast, state } from "../router.js";

export async function renderSavesScreen(navigate, { inGame = false } = {}) {
  const data = await api.get("/api/saves");
  const bySlot = new Map(data.slots.map((s) => [s.slot_number, s]));
  let selectedMode = state.settings.default_mode || "learning";
  let draftName = state.hud?.player_name || "Detective";

  const draw = () => {
    const slotsHtml = [1, 2, 3]
      .map((num) => {
        const s = bySlot.get(num);
        return `
          <div class="panel-subtle slot-card">
            <div>
              <div style="font-weight:700;color:var(--gold);">
                ${s ? `${escapeHtml(s.label)} (${escapeHtml(s.player_name)})` : `Slot ${num} — Empty`}
              </div>
              <div style="font-size:12px;color:var(--text-muted);margin-top:3px;">
                ${
                  s
                    ? `Mode: ${escapeHtml(s.mode)} • Score: ${s.total_score} • Updated: ${escapeHtml(s.updated_at)}`
                    : "Start a fresh Blackwood investigation in this slot."
                }
              </div>
            </div>
            <div class="btn-row">
              ${
                inGame && state.hud
                  ? `<button class="btn btn-accent btn-sm" data-save-slot="${num}">Save Here</button>`
                  : `<button class="btn btn-accent btn-sm" data-${s ? "load" : "new"}-slot="${num}">
                       ${s ? "Load Slot" : "Start New Game"}
                     </button>`
              }
              ${
                s
                  ? `<button class="btn btn-danger btn-sm" data-del-slot="${num}">Delete</button>`
                  : ""
              }
            </div>
          </div>
        `;
      })
      .join("");

    setContent(`
      <main class="screen ${inGame ? "has-bottom-nav" : ""}">
        <div class="container-narrow">
          <div class="page-header">
            <h1 class="page-title">${inGame ? "Save Investigation" : "Save Slots & New Game"}</h1>
            <button class="btn btn-sm" id="btn-back">Back</button>
          </div>

          ${
            inGame
              ? ""
              : `
                <div class="panel" style="margin-bottom:14px;">
                  <label class="field-label" for="player-name-input">Detective Name</label>
                  <input class="text-input" id="player-name-input" maxlength="32"
                         placeholder="Enter your name" value="${escapeHtml(draftName)}">
                  <div style="margin-top:12px;" class="field-label">Question Mode</div>
                  <div class="btn-row">
                    <button class="btn btn-sm ${selectedMode === "learning" ? "btn-emerald" : ""}" id="mode-learn">
                      Learning Mode
                    </button>
                    <button class="btn btn-sm ${selectedMode === "challenge" ? "btn-amber" : ""}" id="mode-chal">
                      Challenge Mode
                    </button>
                  </div>
                  <div style="font-size:12px;color:var(--text-muted);margin-top:8px;">
                    ${
                      selectedMode === "learning"
                        ? "No strict timer, unlimited hints, full explanations, unlimited Skip & Learn."
                        : "120s timer per question, max 2 hints/level, max 1 skip after 1 real attempt, bonus speed score."
                    }
                  </div>
                </div>
              `
          }

          <div class="slots-grid">${slotsHtml}</div>
        </div>
      </main>
    `);

    if (inGame) {
      document.getElementById("app").appendChild(renderBottomNav("saves", navigate));
    }

    document.getElementById("btn-back").addEventListener("click", () => {
      audio.playSfx("click");
      if (inGame && state.hud) navigate("room", { levelId: state.activeLevelId });
      else navigate("menu");
    });

    const nameEl = document.getElementById("player-name-input");
    if (nameEl) {
      nameEl.addEventListener("input", () => {
        draftName = nameEl.value;
      });
    }

    const mLearn = document.getElementById("mode-learn");
    const mChal = document.getElementById("mode-chal");
    if (mLearn && mChal) {
      mLearn.addEventListener("click", () => {
        selectedMode = "learning";
        audio.playSfx("click");
        draw();
      });
      mChal.addEventListener("click", () => {
        selectedMode = "challenge";
        audio.playSfx("click");
        draw();
      });
    }

    document.querySelectorAll("[data-new-slot]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = Number(btn.dataset.newSlot);
        const nameInput = document.getElementById("player-name-input");
        const playerName = (nameInput?.value || "Detective").trim();
        try {
          const res = await api.post("/api/saves/new", {
            player_name: playerName,
            mode: selectedMode,
            slot_number: slot,
          });
          audio.playSfx("click");
          state.hasSave = true;
          state.hud = res.hud;
          state.activeLevelId = 1;
          navigate("intro");
        } catch (err) {
          audio.playSfx("error");
          showToast(err.message);
        }
      });
    });

    document.querySelectorAll("[data-load-slot]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = Number(btn.dataset.loadSlot);
        try {
          const res = await api.post("/api/saves/load", { slot_number: slot });
          audio.playSfx("click");
          state.hasSave = true;
          state.hud = res.hud;
          state.activeLevelId = res.hud.current_level_id;
          navigate("room", { levelId: res.hud.current_level_id });
        } catch (err) {
          showToast(err.message);
        }
      });
    });

    document.querySelectorAll("[data-save-slot]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = Number(btn.dataset.saveSlot);
        try {
          const res = await api.post("/api/saves/save", { slot_number: slot });
          state.hud = res.hud;
          state.hasSave = true;
          audio.playSfx("clue");
          showToast(`Saved progress to Slot ${slot}!`);
          renderSavesScreen(navigate, { inGame: true });
        } catch (err) {
          showToast(err.message);
        }
      });
    });

    document.querySelectorAll("[data-del-slot]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = Number(btn.dataset.delSlot);
        try {
          const res = await api.del(`/api/saves/${slot}`);
          state.hasSave = res.has_save;
          audio.playSfx("click");
          showToast(`Deleted Slot ${slot}.`);
          renderSavesScreen(navigate, { inGame });
        } catch (err) {
          showToast(err.message);
        }
      });
    });
  };

  draw();
}
