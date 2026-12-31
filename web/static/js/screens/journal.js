// Tabbed Detective's Journal (Clues), Inventory, and Case Decisions screen.

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { renderBottomNav, renderHudBar, setContent, state } from "../router.js";

export async function renderJournalScreen(navigate) {
  const data = await api.get("/api/journal");
  state.hud = data.hud;
  let tab = "clues";

  const draw = () => {
    let bodyHtml = "";
    if (tab === "clues") {
      bodyHtml = data.clues.length
        ? data.clues
            .map(
              (c) => `
                <article class="journal-item ${c.is_critical ? "critical" : ""}">
                  <div class="journal-item-title">${escapeHtml(c.title)}</div>
                  <div class="journal-item-meta">
                    Level ${c.level_id}${c.is_critical ? " • CRITICAL EVIDENCE" : ""}
                  </div>
                  <div style="font-size:14px;">${escapeHtml(c.description)}</div>
                </article>
              `
            )
            .join("")
        : `<div class="panel-subtle" style="text-align:center;color:var(--text-muted);">No clues collected yet. Explore rooms and tap glowing objects!</div>`;
    } else if (tab === "items") {
      bodyHtml = data.items.length
        ? data.items
            .map(
              (i) => `
                <article class="journal-item">
                  <div class="journal-item-title">${escapeHtml(i.name)}</div>
                  <div class="journal-item-meta">Acquired in Level ${i.level_id}</div>
                  <div style="font-size:14px;">${escapeHtml(i.description)}</div>
                </article>
              `
            )
            .join("")
        : `<div class="panel-subtle" style="text-align:center;color:var(--text-muted);">Your inventory bag is empty.</div>`;
    } else {
      const entries = Object.entries(data.decisions || {});
      bodyHtml = entries.length
        ? entries
            .map(
              ([k, v]) => `
                <article class="journal-item">
                  <div class="journal-item-title">${escapeHtml(k.replaceAll("_", " ").toUpperCase())}</div>
                  <div style="font-family:var(--font-mono);color:var(--sky);">${escapeHtml(v)}</div>
                </article>
              `
            )
            .join("")
        : `<div class="panel-subtle" style="text-align:center;color:var(--text-muted);">No major decisions logged yet.</div>`;
    }

    setContent(`
      <main class="screen has-bottom-nav">
        <div class="container">
          ${renderHudBar("Journal & Inventory", data.hud)}
          <div class="tabs">
            <button class="btn btn-sm ${tab === "clues" ? "btn-accent" : ""}" data-tab="clues">
              Clues (${data.clues.length})
            </button>
            <button class="btn btn-sm ${tab === "items" ? "btn-accent" : ""}" data-tab="items">
              Bag (${data.items.length})
            </button>
            <button class="btn btn-sm ${tab === "decisions" ? "btn-accent" : ""}" data-tab="decisions">
              Choices
            </button>
          </div>
          ${bodyHtml}
        </div>
      </main>
    `);

    document.getElementById("app").appendChild(renderBottomNav("journal", navigate));

    document.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        audio.playSfx("click");
        tab = btn.dataset.tab;
        draw();
      });
    });
  };

  draw();
}
