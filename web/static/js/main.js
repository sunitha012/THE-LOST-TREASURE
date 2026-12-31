// Application bootstrap: service worker, PWA install prompt, ambient motes & view router.

import { audio } from "./audio.js";
import { showToast, state } from "./router.js";
import { renderAccountScreen } from "./screens/account.js";
import { renderDashboardScreen } from "./screens/dashboard.js";
import { renderDialogueScreen } from "./screens/dialogue.js";
import { renderEndingScreen } from "./screens/ending.js";
import { renderIntroScreen } from "./screens/intro.js";
import { renderJournalScreen } from "./screens/journal.js";
import { renderMapScreen } from "./screens/map.js";
import { renderMenuScreen } from "./screens/menu.js";
import { renderPuzzleScreen } from "./screens/puzzle.js";
import { renderRoomScreen } from "./screens/room.js";
import { renderSavesScreen } from "./screens/saves.js";
import { renderSettingsScreen } from "./screens/settings.js";

const ROUTES = {
  menu: renderMenuScreen,
  account: renderAccountScreen,
  saves: renderSavesScreen,
  settings: renderSettingsScreen,
  intro: renderIntroScreen,
  map: renderMapScreen,
  room: renderRoomScreen,
  dialogue: renderDialogueScreen,
  journal: renderJournalScreen,
  puzzle: renderPuzzleScreen,
  dashboard: renderDashboardScreen,
  ending: renderEndingScreen,
};

async function navigate(view, params = {}) {
  const fn = ROUTES[view] || renderMenuScreen;
  state.activeView = view;
  try {
    await fn(navigate, params);
  } catch (err) {
    showToast(err.message || "Something went wrong.");
    if (view !== "menu") {
      renderMenuScreen(navigate);
    }
  }
}

function spawnMotes() {
  const box = document.getElementById("motes");
  if (!box) return;
  for (let i = 0; i < 20; i += 1) {
    const el = document.createElement("span");
    el.className = "mote";
    el.style.left = `${(i * 17 + 7) % 100}%`;
    el.style.animationDuration = `${11 + (i % 7) * 2.2}s`;
    el.style.animationDelay = `${(i * 1.1) % 10}s`;
    box.appendChild(el);
  }
}

// Unlock Web Audio on first user interaction (required on Android Chrome).
window.addEventListener("pointerdown", () => audio.unlock(), { once: true });

// Register PWA Service Worker.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

// Capture Android Chrome's install prompt so Main Menu can offer "Install App".
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  state.installPrompt = event;
  if (state.activeView === "menu") {
    renderMenuScreen(navigate);
  }
});

spawnMotes();
navigate("menu");
