// Player Account Screen — Register, Login, Logout (PostgreSQL-backed in production).

import { api, escapeHtml } from "../api.js";
import { audio } from "../audio.js";
import { setContent, showToast } from "../router.js";

export async function renderAccountScreen(navigate) {
  const me = await api.get("/api/auth/me");
  let tab = "login";
  let errorMsg = "";

  const draw = () => {
    if (me.authenticated && me.account) {
      setContent(`
        <main class="screen" style="justify-content:center;">
          <div class="container-narrow">
            <div class="panel" style="text-align:center;">
              <div class="eyebrow" style="color:var(--gold);">PERSISTENT ACCOUNT (${escapeHtml(me.backend.toUpperCase())})</div>
              <h1 class="page-title" style="margin:10px 0 6px;">${escapeHtml(me.account.username)}</h1>
              <p style="font-size:14px;color:var(--text-muted);margin:0 0 18px;">
                Your saves sync securely to this account across phones and laptops.
              </p>
              <div class="btn-row">
                <button class="btn btn-accent" id="btn-acc-menu">Main Menu</button>
                <button class="btn btn-danger" id="btn-acc-logout">Log Out</button>
              </div>
            </div>
          </div>
        </main>
      `);
      document.getElementById("btn-acc-menu").addEventListener("click", () => {
        audio.playSfx("click");
        navigate("menu");
      });
      document.getElementById("btn-acc-logout").addEventListener("click", async () => {
        await api.post("/api/auth/logout");
        audio.playSfx("click");
        showToast("Logged out.");
        navigate("menu");
      });
      return;
    }

    setContent(`
      <main class="screen" style="justify-content:center;">
        <div class="container-narrow">
          <div class="page-header">
            <h1 class="page-title">Detective Account</h1>
            <button class="btn btn-sm" id="btn-acc-back">Back</button>
          </div>
          <div class="panel">
            <div class="tabs">
              <button class="btn btn-sm ${tab === "login" ? "btn-accent" : ""}" id="tab-login">Sign In</button>
              <button class="btn btn-sm ${tab === "register" ? "btn-accent" : ""}" id="tab-register">Create Account</button>
            </div>
            <label class="field-label" for="auth-user">Username (3–24 letters, numbers, _)</label>
            <input class="text-input" id="auth-user" autocomplete="username" maxlength="24" placeholder="e.g. arjun_detective">
            <label class="field-label" for="auth-pass" style="margin-top:12px;">Password (min 6 characters)</label>
            <input class="text-input" id="auth-pass" type="password" autocomplete="${tab === "login" ? "current-password" : "new-password"}" placeholder="Enter password">
            ${errorMsg ? `<div class="feedback-banner feedback-error">${escapeHtml(errorMsg)}</div>` : ""}
            <button class="btn btn-accent btn-block" id="btn-auth-submit" style="margin-top:16px;">
              ${tab === "login" ? "Sign In" : "Create Account"}
            </button>
            <p style="font-size:12px;color:var(--text-muted);text-align:center;margin:12px 0 0;">
              Database: ${escapeHtml(me.backend.toUpperCase())} &bull; Passwords hashed securely with PBKDF2.
            </p>
          </div>
        </div>
      </main>
    `);

    document.getElementById("btn-acc-back").addEventListener("click", () => {
      audio.playSfx("click");
      navigate("menu");
    });
    document.getElementById("tab-login").addEventListener("click", () => {
      tab = "login";
      errorMsg = "";
      draw();
    });
    document.getElementById("tab-register").addEventListener("click", () => {
      tab = "register";
      errorMsg = "";
      draw();
    });
    document.getElementById("btn-auth-submit").addEventListener("click", async () => {
      const username = document.getElementById("auth-user").value.trim();
      const password = document.getElementById("auth-pass").value;
      try {
        await api.post(`/api/auth/${tab}`, { username, password });
        audio.playSfx("clue");
        showToast(tab === "login" ? `Welcome back, ${username}!` : `Account created: ${username}`);
        navigate("menu");
      } catch (err) {
        audio.playSfx("error");
        errorMsg = err.message;
        draw();
      }
    });
  };

  draw();
}
