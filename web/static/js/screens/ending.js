// Final Ending reveal screen (Master Detective / Truth Seeker / Treasure Hunter).

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { setContent, state } from "../router.js";

export async function renderEndingScreen(navigate) {
  let data;
  try {
    data = await api.get("/api/v2/ending");
  } catch {
    data = await api.get("/api/ending");
  }
  const e = data.ending;
  const h = data.hud;
  state.hud = h;

  const cls =
    e.ending_id === "master_detective"
      ? "ending-master"
      : e.ending_id === "truth_seeker"
        ? "ending-truth"
        : "ending-treasure";

  setContent(`
    <main class="screen" style="justify-content:center;">
      <div class="container-narrow">
        <div class="panel" style="text-align:center;padding:30px 22px;">
          <div class="eyebrow">CASE CLOSED — THE BLACKWOOD MYSTERY</div>
          <h1 class="ending-title ${cls}">${escapeHtml(e.title)}</h1>
          <div class="game-subtitle" style="margin-bottom:18px;">${escapeHtml(e.tagline)}</div>
          <hr style="border:none;border-top:1px solid var(--border-gold-dim);margin:0 0 18px;">
          <p class="modal-body">${escapeHtml(e.summary)}</p>
          <div class="chip chip-learning" style="margin-bottom:14px;">${escapeHtml(e.verdict_note)}</div>
          <div style="font-family:var(--font-mono);font-size:12px;color:var(--text-muted);margin-bottom:20px;">
            Score: ${h.total_score} • Clues: ${h.clues_count} • Best Streak: ${h.best_streak} • Badges: ${h.achievements_count}
          </div>
          <div class="btn-row">
            <button class="btn" id="btn-menu">Main Menu</button>
            <button class="btn btn-accent" id="btn-dash">View Dashboard</button>
          </div>
        </div>
      </div>
    </main>
  `);

  document.getElementById("btn-menu").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("menu");
  });
  document.getElementById("btn-dash").addEventListener("click", () => {
    audio.playSfx("click");
    navigate("dashboard");
  });
}
