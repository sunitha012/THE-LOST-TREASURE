// Lightweight client state, modal dialog, toast banner, and screen router.

import { escapeHtml } from "./api.js";
import { audio } from "./audio.js";

export const state = {
  hasSave: false,
  hud: null,
  settings: {
    music_volume: 0.55,
    sfx_volume: 0.75,
    muted: false,
    default_mode: "learning",
  },
  installPrompt: null,
  activeView: "menu",
  activeLevelId: 1,
  lastTimerCleanup: null,
};

const appEl = () => document.getElementById("app");
const modalRoot = () => document.getElementById("modal-root");
const toastRoot = () => document.getElementById("toast-root");

let toastTimer = null;

export function showToast(message, durationMs = 2600) {
  const root = toastRoot();
  root.innerHTML = `<div class="toast">${escapeHtml(message)}</div>`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    root.innerHTML = "";
  }, durationMs);
}

export function closeModal() {
  modalRoot().innerHTML = "";
}

export function showModal({
  title,
  message,
  primaryLabel = "OK",
  onPrimary = null,
  secondaryLabel = null,
  onSecondary = null,
}) {
  const root = modalRoot();
  root.innerHTML = `
    <div class="modal-backdrop" role="dialog" aria-modal="true">
      <div class="modal-card">
        <h2 class="modal-title">${escapeHtml(title)}</h2>
        <div class="modal-body">${escapeHtml(message)}</div>
        <div class="btn-row">
          ${secondaryLabel ? `<button class="btn" id="modal-sec">${escapeHtml(secondaryLabel)}</button>` : ""}
          <button class="btn btn-accent" id="modal-pri">${escapeHtml(primaryLabel)}</button>
        </div>
      </div>
    </div>
  `;
  const pri = document.getElementById("modal-pri");
  pri.addEventListener("click", () => {
    audio.playSfx("click");
    closeModal();
    if (onPrimary) onPrimary();
  });
  const sec = document.getElementById("modal-sec");
  if (sec) {
    sec.addEventListener("click", () => {
      audio.playSfx("click");
      closeModal();
      if (onSecondary) onSecondary();
    });
  }
}

export function setContent(html) {
  if (typeof state.lastTimerCleanup === "function") {
    state.lastTimerCleanup();
    state.lastTimerCleanup = null;
  }
  closeModal();
  appEl().innerHTML = html;
  window.scrollTo({ top: 0, behavior: "instant" });
}

export function renderHudBar(title, hud) {
  if (!hud) return "";
  const isLearn = hud.mode === "learning";
  return `
    <header class="hud-bar">
      <div class="hud-title">${escapeHtml(title)}</div>
      <div class="hud-stats">
        <span>${hud.total_score} pts</span>
        <span>•</span>
        <span>${hud.clues_count} ${hud.clues_count === 1 ? "clue" : "clues"}</span>
        <span>•</span>
        <span>${hud.completed_levels}/${hud.total_levels}</span>
        <span class="chip ${isLearn ? "chip-learning" : "chip-challenge"}">
          ${isLearn ? "LEARNING" : "CHALLENGE"}
        </span>
      </div>
    </header>
  `;
}

export function renderBottomNav(activeKey, navigate) {
  const items = [
    ["room", "RM", "Room"],
    ["journal", "JR", "Journal"],
    ["map", "MP", "Map"],
    ["saves", "SV", "Save"],
    ["menu", "MN", "Menu"],
  ];
  const nav = document.createElement("nav");
  nav.className = "bottom-nav";
  nav.setAttribute("aria-label", "Primary navigation");
  nav.innerHTML = items
    .map(
      ([key, icon, label]) => `
        <button class="nav-item ${activeKey === key ? "active" : ""}" data-nav="${key}">
          <span class="nav-icon">${icon}</span>
          <span>${label}</span>
        </button>
      `
    )
    .join("");
  nav.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      audio.playSfx("click");
      const target = btn.dataset.nav;
      if (target === "room") navigate("room", { levelId: state.activeLevelId });
      else if (target === "saves") navigate("saves", { inGame: true });
      else navigate(target);
    });
  });
  return nav;
}
