// Story Introduction screen (4 cinematic beats leading straight into Level 1).

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { setContent, state } from "../router.js";

export async function renderIntroScreen(navigate) {
  const { beats } = await api.get("/api/story-intro");
  let idx = 0;

  const draw = () => {
    const beat = beats[idx];
    const isLast = idx === beats.length - 1;
    const pips = beats
      .map(
        (_, i) =>
          `<span style="display:inline-block;width:${i === idx ? 12 : 8}px;height:${i === idx ? 12 : 8}px;border-radius:50%;background:${i === idx ? "var(--gold)" : "var(--border)"};"></span>`
      )
      .join("");

    setContent(`
      <main class="screen" style="justify-content:center;">
        <div class="container-narrow">
          <div class="panel" style="text-align:center;padding:28px 22px;">
            <div class="eyebrow" style="color:var(--gold);margin-bottom:14px;">
              ${escapeHtml(beat.heading)}
            </div>
            <hr style="border:none;border-top:1px solid var(--border);margin:0 0 22px;">
            <p class="dialogue-text" style="min-height:150px;">${escapeHtml(beat.text)}</p>
            <div style="display:flex;justify-content:center;gap:10px;margin:24px 0 18px;">
              ${pips}
            </div>
            <div class="btn-row">
              <button class="btn" id="btn-skip-intro">${isLast ? "Main Menu" : "Skip Intro"}</button>
              <button class="btn btn-accent" id="btn-next-beat">
                ${isLast ? "Begin Investigation" : "Continue"}
              </button>
            </div>
          </div>
        </div>
      </main>
    `);

    const startLevel1 = () => {
      state.activeLevelId = 1;
      navigate("room", { levelId: 1 });
    };

    document.getElementById("btn-skip-intro").addEventListener("click", () => {
      audio.playSfx("click");
      if (isLast) navigate("menu");
      else startLevel1();
    });

    document.getElementById("btn-next-beat").addEventListener("click", () => {
      audio.playSfx("click");
      if (isLast) startLevel1();
      else {
        idx += 1;
        draw();
      }
    });
  };

  draw();
}
