// Player Dashboard screen displaying KPIs, topic accuracy bars, badges, and Review Later.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { renderBottomNav, setContent, state } from "../router.js";

export async function renderDashboardScreen(navigate) {
  const data = await api.get("/api/dashboard");
  const hud = data.hud;
  if (hud) state.hud = hud;

  const kpisHtml = hud
    ? `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">SCORE</div><div class="kpi-val">${hud.total_score}</div></div>
        <div class="kpi-card"><div class="kpi-label">LEVELS</div><div class="kpi-val" style="color:var(--emerald);">${hud.completed_levels}/15</div></div>
        <div class="kpi-card"><div class="kpi-label">CLUES</div><div class="kpi-val" style="color:var(--sky);">${hud.clues_count}</div></div>
        <div class="kpi-card"><div class="kpi-label">BEST STREAK</div><div class="kpi-val" style="color:var(--amber);">${hud.best_streak}</div></div>
        <div class="kpi-card"><div class="kpi-label">REVIEW LATER</div><div class="kpi-val" style="color:var(--crimson);">${data.review_later.length}</div></div>
      </div>
    `
    : `<div class="panel-subtle" style="margin-bottom:14px;text-align:center;color:var(--text-muted);">Start a New Game to track your score, topic accuracy, and achievements!</div>`;

  const catHtml = data.categories.length
    ? data.categories
        .map(
          (c) => `
            <div class="bar-row">
              <div class="bar-meta">
                <span>${escapeHtml(c.category)}</span>
                <span>${c.correct}/${c.total} (${c.accuracy_pct}%)${c.skipped ? ` • ${c.skipped} skip` : ""}</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill" style="width:${c.accuracy_pct}%;background:${c.accuracy_pct >= 70 ? "var(--emerald)" : "var(--amber)"};"></div>
              </div>
            </div>
          `
        )
        .join("")
    : `<div style="color:var(--text-muted);font-size:14px;">Answer mystery box questions to build accuracy stats.</div>`;

  const achCount = data.achievements.filter((a) => a.unlocked).length;
  const achHtml = data.achievements
    .map(
      (a) => `
        <div class="ach-card ${a.unlocked ? "unlocked" : ""}">
          <div class="ach-title">${a.unlocked ? "[+]" : "[ ]"} ${escapeHtml(a.title)}</div>
          <div class="ach-desc">${escapeHtml(a.description)}</div>
        </div>
      `
    )
    .join("");

  const reviewHtml = data.review_later.length
    ? `
      <section class="panel" style="margin-top:14px;">
        <h2 class="chapter-heading" style="color:var(--gold);">Review Later (Skipped Questions)</h2>
        ${data.review_later
          .map(
            (r) => `
              <div class="journal-item">
                <div class="journal-item-meta">Level ${r.level_id} • ${escapeHtml(r.category)}</div>
                <div style="font-weight:600;margin-bottom:4px;">${escapeHtml(r.prompt)}</div>
                <div style="font-size:13px;color:var(--text-muted);">${escapeHtml(r.explanation)}</div>
              </div>
            `
          )
          .join("")}
      </section>
    `
    : "";

  setContent(`
    <main class="screen ${hud ? "has-bottom-nav" : ""}">
      <div class="container">
        <div class="page-header">
          <h1 class="page-title">Player Dashboard</h1>
          <button class="btn btn-sm" id="btn-back">Back</button>
        </div>
        ${kpisHtml}
        <div class="dash-columns">
          <section class="panel">
            <h2 class="chapter-heading" style="color:var(--gold);">Accuracy by Topic</h2>
            ${catHtml}
          </section>
          <section class="panel">
            <h2 class="chapter-heading" style="color:var(--gold);">Achievements (${achCount}/${data.achievements.length})</h2>
            <div class="ach-grid">${achHtml}</div>
          </section>
        </div>
        ${reviewHtml}
      </div>
    </main>
  `);

  if (hud) {
    document.getElementById("app").appendChild(renderBottomNav("map", navigate));
  }

  document.getElementById("btn-back").addEventListener("click", () => {
    audio.playSfx("click");
    if (hud) navigate("map");
    else navigate("menu");
  });
}
