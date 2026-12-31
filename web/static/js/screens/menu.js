// Main Menu screen.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { setContent, showToast, state } from "../router.js";

export async function renderMenuScreen(navigate) {
  try {
    const sess = await api.get("/api/session");
    state.hasSave = sess.has_save;
    state.hud = sess.active_game;
    state.settings = sess.settings;
    audio.configure(sess.settings);
  } catch (err) {
    showToast(err.message);
  }

  const isLearn = state.settings.default_mode === "learning";
  setContent(`
    <main class="screen menu-screen">
      <div>
        <div class="eyebrow">BLACKWOOD ARCHIVE &bull; CASE FILE 1998</div>
        <h1 class="game-title">THE LOST TREASURE</h1>
        <div class="gold-divider"><span></span></div>
        <p class="game-subtitle">The Blackwood Mystery</p>
      </div>

      <div class="chip ${isLearn ? "chip-learning" : "chip-challenge"}">
        MODE: ${isLearn ? "LEARNING" : "CHALLENGE"}
      </div>

      <div class="menu-actions">
        <button class="btn btn-accent" id="btn-new-game">New Game / Save Slots</button>
        <button class="btn" id="btn-continue" ${state.hasSave ? "" : "disabled"}>
          <span>Continue Game</span>
          <span class="btn-badge">${state.hasSave ? "RESUME" : "NO SAVE"}</span>
        </button>
        <button class="btn" id="btn-dashboard">Player Dashboard</button>
        <button class="btn" id="btn-account">Account / Sign In</button>
        <button class="btn" id="btn-settings">Settings &amp; Audio</button>
        ${
          state.installPrompt
            ? `<button class="btn btn-emerald" id="btn-install">Install App on Phone</button>`
            : ""
        }
      </div>

      <div class="menu-footer">
        15 Levels &bull; 5 Chapters &bull; 3 Endings &bull; Touch &amp; Desktop Ready
      </div>
    </main>
  `);

  document.getElementById("btn-new-game").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("saves", { inGame: false });
  });

  document.getElementById("btn-continue").addEventListener("click", async () => {
    if (!state.hasSave) return;
    audio.playSfx("click");
    const lvlId = state.hud ? state.hud.current_level_id : 1;
    state.activeLevelId = lvlId;
    navigate("room", { levelId: lvlId });
  });

  document.getElementById("btn-dashboard").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("dashboard");
  });

  document.getElementById("btn-account").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("account");
  });

  document.getElementById("btn-settings").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("settings");
  });

  const installBtn = document.getElementById("btn-install");
  if (installBtn && state.installPrompt) {
    installBtn.addEventListener("click", async () => {
      state.installPrompt.prompt();
      await state.installPrompt.userChoice;
      state.installPrompt = null;
      renderMenuScreen(navigate);
    });
  }

  // Keep lint-happy reference to escapeHtml in case future dynamic labels are added.
  void escapeHtml;
}
