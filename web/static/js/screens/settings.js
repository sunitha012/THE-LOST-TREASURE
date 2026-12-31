// Settings & Audio Control screen (persisted per device via PUT /api/settings).

import { api } from "../api.js";
import { audio } from "../audio.js";
import { setContent, showToast, state } from "../router.js";

export async function renderSettingsScreen(navigate) {
  const s = await api.get("/api/settings");
  state.settings = s;
  audio.configure(s);

  const render = () => {
    setContent(`
      <main class="screen">
        <div class="container-narrow">
          <div class="page-header">
            <h1 class="page-title">Settings &amp; Audio</h1>
            <button class="btn btn-sm" id="btn-back">Save &amp; Back</button>
          </div>

          <div class="panel">
            <div class="field-label">Music Volume</div>
            <div class="slider-row">
              <input type="range" id="music-range" min="0" max="100" value="${Math.round(s.music_volume * 100)}">
              <span class="slider-pct" id="music-pct">${Math.round(s.music_volume * 100)}%</span>
            </div>

            <div class="field-label">SFX Volume</div>
            <div class="slider-row">
              <input type="range" id="sfx-range" min="0" max="100" value="${Math.round(s.sfx_volume * 100)}">
              <span class="slider-pct" id="sfx-pct">${Math.round(s.sfx_volume * 100)}%</span>
            </div>

            <button class="btn btn-block ${s.muted ? "btn-danger" : "btn-emerald"}" id="btn-mute">
              ${s.muted ? "Audio: MUTED (Tap to Unmute)" : "Audio: ON (Tap to Mute)"}
            </button>

            <hr style="border:none;border-top:1px solid var(--border);margin:20px 0;">

            <div class="field-label">Default Question Mode</div>
            <div class="btn-row">
              <button class="btn ${s.default_mode === "learning" ? "btn-emerald" : ""}" id="btn-learn">
                Learning Mode
              </button>
              <button class="btn ${s.default_mode === "challenge" ? "btn-amber" : ""}" id="btn-chal">
                Challenge Mode
              </button>
            </div>
            <p style="font-size:13px;color:var(--text-muted);margin:10px 0 0;">
              ${
                s.default_mode === "learning"
                  ? "Learning Mode: No strict timer, unlimited hints, full explanations, unlimited Skip & Learn."
                  : "Challenge Mode: 120s timer per question, max 2 hints/level, max 1 skip after 1 real attempt, bonus scoring."
              }
            </p>
          </div>
        </div>
      </main>
    `);

    const musicRange = document.getElementById("music-range");
    const sfxRange = document.getElementById("sfx-range");
    musicRange.addEventListener("input", () => {
      s.music_volume = Number(musicRange.value) / 100;
      document.getElementById("music-pct").textContent = `${musicRange.value}%`;
      audio.configure(s);
    });
    sfxRange.addEventListener("input", () => {
      s.sfx_volume = Number(sfxRange.value) / 100;
      document.getElementById("sfx-pct").textContent = `${sfxRange.value}%`;
      audio.configure(s);
    });
    document.getElementById("btn-mute").addEventListener("click", () => {
      s.muted = !s.muted;
      audio.configure(s);
      if (!s.muted) audio.playMusic();
      render();
    });
    document.getElementById("btn-learn").addEventListener("click", () => {
      s.default_mode = "learning";
      audio.playSfx("click");
      render();
    });
    document.getElementById("btn-chal").addEventListener("click", () => {
      s.default_mode = "challenge";
      audio.playSfx("click");
      render();
    });
    document.getElementById("btn-back").addEventListener("click", async () => {
      try {
        const saved = await api.put("/api/settings", s);
        state.settings = saved;
        audio.configure(saved);
        audio.playSfx("click");
        showToast("Settings saved.");
      } catch (err) {
        showToast(err.message);
      }
      navigate("menu");
    });
  };

  render();
}
