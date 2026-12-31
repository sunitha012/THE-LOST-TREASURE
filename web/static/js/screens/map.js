// Illustrated Chapter Map displaying all 5 chapters and 15 playable rooms.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { renderBottomNav, renderHudBar, setContent, state } from "../router.js";

export async function renderMapScreen(navigate) {
  const data = await api.get("/api/v2/map");
  state.hud = data.hud;

  const chaptersHtml = data.chapters
    .map(
      (ch) => `
        <section class="chapter-block">
          <h2 class="chapter-heading">${escapeHtml(ch.title)}</h2>
          <div class="levels-grid">
            ${ch.levels
              .map((lvl) => {
                const isCurrent = lvl.level_id === data.hud.current_level_id && lvl.unlocked;
                const badge = lvl.safe_unlocked
                  ? "OPEN"
                  : lvl.unlocked
                    ? `${lvl.letters_collected}/5 LETTERS`
                    : "LOCKED";
                const cls = [
                  "map-thumb-card",
                  lvl.unlocked ? "unlocked" : "",
                  lvl.safe_unlocked ? "completed" : "",
                  isCurrent ? "current" : "",
                ].join(" ");
                return `
                  <button class="${cls}" data-level-id="${lvl.level_id}" ${lvl.unlocked ? "" : "disabled"}>
                    <img class="map-thumb-img" src="${escapeHtml(lvl.background_url)}" alt="${escapeHtml(lvl.title)}" loading="lazy">
                    <div class="map-thumb-body">
                      <div class="map-thumb-title">Lv ${lvl.level_id}: ${escapeHtml(lvl.title)}</div>
                      <div class="map-thumb-meta">
                        <span>${escapeHtml(lvl.safe_title)}</span>
                        <span class="chip ${lvl.safe_unlocked ? "chip-learning" : lvl.unlocked ? "chip-gold" : ""}">${badge}</span>
                      </div>
                    </div>
                  </button>
                `;
              })
              .join("")}
          </div>
        </section>
      `
    )
    .join("");

  setContent(`
    <main class="screen has-bottom-nav">
      <div class="container">
        ${renderHudBar("Investigation Map", data.hud)}
        <div class="page-header">
          <h1 class="page-title">5 Chapters &bull; 15 Rooms</h1>
          <button class="btn btn-sm" id="btn-dash">Dashboard</button>
        </div>
        ${chaptersHtml}
      </div>
    </main>
  `);

  document.getElementById("app").appendChild(renderBottomNav("map", navigate));

  document.getElementById("btn-dash").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("dashboard");
  });

  document.querySelectorAll("[data-level-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const levelId = Number(btn.dataset.levelId);
      audio.playSfx("click");
      state.activeLevelId = levelId;
      navigate("room", { levelId });
    });
  });
}
