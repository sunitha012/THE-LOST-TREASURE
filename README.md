# THE LOST TREASURE

A complete 2D point-and-click mystery adventure, treasure hunt, and educational coding game built with **Python 3.13**, **Pygame**, **OOP**, **SQLite**, and **Pillow**.

## Features Implemented
- **Storyline:** The Blackwood Mystery (*The Sunken Ledger*) across **5 chapters and 15 playable levels**.
- **Point-and-Click Exploration:** 15 unique room environments, glowing interactive hotspots, clues, inventory items, and 3 suspects (**Richard Vance**, **Eleanor Ward**, **Victor Hale**) with branching dialogues.
- **5-Digit Mystery Box Puzzles:** **75 escalating questions** covering Mystery Clues, Logic & Math, Python (output prediction, find error, debug, code writing), SQL, OOP, English, Computer Science, and General Knowledge.
- **Safe Isolated Code Execution:** Player-submitted Python code runs inside an isolated child subprocess with AST validation, stripped builtins, and a 2-second timeout. SQL puzzles run against fresh read-only `:memory:` SQLite databases.
- **Two Question Modes:** **Learning Mode** (untimed, unlimited hints/skips, full explanations) and **Challenge Mode** (120s timer, max 2 hints/level, max 1 skip/level after 1 attempt, bonus scoring).
- **Persistence & Meta:** SQLite-backed profiles, 3 independent save/load slots, settings persistence, Detective's Journal & Inventory, Chapter Map, **Player Dashboard** (accuracy charts by topic, review-later count), **10 Achievements**, and **3 Endings** (*Master Detective*, *Truth Seeker*, *Treasure Hunter*).

## How to Run

```powershell
cd "C:\Users\saini\.gemini\antigravity\scratch\THE LOST TREASURE"

# Launch the game using the project's Python 3.13 virtual environment
.\.venv\Scripts\python.exe main.py

# Run all automated tests
.\.venv\Scripts\python.exe -m pytest

# Run linter
.\.venv\Scripts\ruff.exe check .

# Optional: rebuild JSON content / re-seed SQLite / regenerate placeholder art
.\.venv\Scripts\python.exe scripts\build_content.py
.\.venv\Scripts\python.exe scripts\seed_db.py
.\.venv\Scripts\python.exe scripts\generate_assets.py
```

## Documentation
- [Story Bible](docs/story_bible.md) — Canon truth, suspects, chapters, endings, Skip & Learn rules
- [Development Log](docs/development_log.md) — Completed phases, asset replacement guide, and known limitations
