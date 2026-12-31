# THE LOST TREASURE — Web & Mobile Edition (Android + Desktop)

Play the complete **5-chapter, 15-level** Blackwood Mystery directly in your browser on **Android phones, tablets, and desktops** — while keeping the original desktop Pygame version completely untouched.

---

## 1. Start the Server (Windows PC)

```powershell
cd "C:\Users\saini\.gemini\antigravity\scratch\THE LOST TREASURE"
.\.venv\Scripts\python.exe run_web.py
```

The terminal prints two URLs:
- **This PC:** `http://127.0.0.1:5000`
- **Android phone (same Wi-Fi):** `http://<YOUR-LAPTOP-IP>:5000`

### Stop the Server
Press **`Ctrl + C`** in the PowerShell window running `run_web.py`.

---

## 2. Connect Your Android Phone (Same Wi-Fi)

1. Ensure both your Windows laptop and Android phone are connected to the **exact same Wi-Fi network** (avoid guest Wi-Fi networks with device isolation).
2. On your Android phone, open **Chrome** and type the exact `http://<YOUR-LAPTOP-IP>:5000` URL printed by `run_web.py`.
3. **If the page won't load (Windows Firewall):**
   - Windows may prompt **"Allow Python to communicate on private networks"** the first time — click **Allow** for **Private networks**.
   - Or add a temporary inbound rule in **Windows Defender Firewall → Advanced Settings → Inbound Rules → New Rule → Port → TCP `5000` → Allow the connection (Private network only)**.
   - Do **not** allow port `5000` on Public Wi-Fi networks.

---

## 3. Saves & Player Privacy
- Web progress is stored in **`saves_web/players/<random-uuid>.db`**, completely separate from the desktop Pygame database (`saves/the_lost_treasure.db`).
- Each phone/browser gets its own HTTP-only signed session cookie and 3 independent save slots — two phones never overwrite each other.
- Python coding puzzles run via an isolated child subprocess (AST safety allow-list, stripped builtins, 2s timeout, rate-limited). SQL puzzles run inside fresh read-only `:memory:` SQLite databases.

---

## 4. Add to Android Home Screen (PWA)
- **Complete PWA included:** `/manifest.json`, `/sw.js`, and gold compass icons (`192×192`, `512×512`).
- **Over plain HTTP (local Wi-Fi IP):** Chrome does not show the automatic *"Install App"* banner for security reasons, so tap **⋮ (Menu) → Add to Home screen**.
- **Over HTTPS (later, when publicly hosted or tunneled securely):** Android Chrome automatically unlocks the full standalone **"Install App"** button directly on the Main Menu and launches fullscreen without the browser address bar.

---

## 5. Later Public Hosting Readiness
- Set environment variables before launching:
  - `TLT_SECRET_KEY=<long-random-secret>`
  - `TLT_HTTPS=1` (enables `Secure` session cookies behind HTTPS)
  - `TLT_WEB_PORT=<assigned-port>`
- **Security reminder before exposing to strangers:** For open public internet hosting, move Python challenge execution from server-side `SafeCodeRunner` into client-side **Pyodide (WebAssembly)** or hardened containers.
