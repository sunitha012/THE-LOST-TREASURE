"""Generate all 15 level JSON files and the 75-question bank JSON cleanly.

Every generated file is standard readable JSON under `data/`, so individual
rooms, clues, or questions can be tuned directly later.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
LEVELS_DIR = ROOT / "data" / "levels"
QUESTIONS_DIR = ROOT / "data" / "questions"


def _level_hotspot(
    hid: str,
    label: str,
    kind: str,
    rect: list[int],
    inspect_text: str,
    **extra: Any,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": hid,
        "label": label,
        "kind": kind,
        "rect": rect,
        "inspect_text": inspect_text,
    }
    data.update({k: v for k, v in extra.items() if v is not None})
    return data


def build_levels() -> list[dict[str, Any]]:
    """Return 15 cohesive mystery levels spanning 5 chapters."""
    specs = [
        # --- CHAPTER 1: MANSION MYSTERY ---
        (
            1, 1, "Mansion Mystery", "The Grand Foyer", "Blackwood Manor — Entrance Hall",
            "You arrive at Blackwood Manor after receiving the 2026 anonymous letter. Rain taps "
            "the stained glass as a dust-covered brass console catches your flashlight.",
            "Inspect the foyer clues and unlock the Entrance Dispatch Box.",
            "The foyer box clicks open, revealing the brass key to Alexander's private study.",
            "Entrance Dispatch Box",
            "A 5-dial brass lock guarding the key to Alexander's Study.",
            None, False,
            [
                _level_hotspot(
                    "l1_letter", "Anonymous Letter", "clue", [150, 390, 170, 120],
                    "The wax seal bears the initials 'E.W.' beside a stamped date: 1998-10-14.",
                    sprite_key="objects/letter",
                    clue_id="clue_wax_seal", clue_title="Wax-Sealed Letter (1998-10-14)",
                    clue_description="Dated October 14, 1998 — four days before the storm — and sealed with 'E.W.'",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l1_key", "Antique Lantern Key", "item", [460, 420, 145, 110],
                    "A tarnished iron key tagged 'Manor East Wing'. You pocket it carefully.",
                    sprite_key="objects/key",
                    item_id="item_manor_key", item_name="East Wing Key",
                    item_description="Unlocks old wooden drawers inside Blackwood Manor.",
                ),
                _level_hotspot(
                    "l1_portrait", "Alexander's Portrait", "inspect", [720, 210, 180, 210],
                    "The frame hangs slightly crooked, hiding fresh scratch marks on the wallpaper.",
                    sprite_key="objects/portrait",
                ),
                _level_hotspot(
                    "l1_box", "Entrance Dispatch Box", "box", [950, 415, 190, 145],
                    "A 5-digit mahogany lockbox left beneath the stairwell.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            2, 1, "Mansion Mystery", "Alexander's Study", "Blackwood Manor — Upstairs",
            "Bookshelves tower over a carved oak desk. An antique map lies pinned beneath a "
            "cracked compass, and pages of a leather diary sit half-burned in the grate.",
            "Examine the map and diary scraps to unlock the Study Cipher Chest.",
            "Inside lies a torn map corner pointing toward Blackwood's private archive.",
            "Study Cipher Chest",
            "Five rotating brass rings etched with arithmetic and Python glyphs.",
            None, False,
            [
                _level_hotspot(
                    "l2_map", "Torn Treasure Map", "clue", [165, 380, 210, 130],
                    "The map circles Blackwood Cove at bearing 270 degrees west of the mainland pier.",
                    sprite_key="objects/map",
                    clue_id="clue_map_bearing", clue_title="Map Bearing: 270° West",
                    clue_description="Alexander marked a hidden cove directly west (270°) of the old pier.",
                    is_critical_clue=False,
                ),
                _level_hotspot(
                    "l2_diary", "Charred Diary Entry", "item", [510, 430, 150, 105],
                    "Only the final line survives: 'Trust no partner when the ledger stops balancing.'",
                    sprite_key="objects/diary",
                    item_id="item_charred_diary", item_name="Charred Diary",
                    item_description="Warns about a partner manipulating the 1998 expedition ledger.",
                ),
                _level_hotspot(
                    "l2_box", "Study Cipher Chest", "box", [900, 395, 200, 150],
                    "Alexander's desk safe holds his hidden archive pass.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            3, 1, "Mansion Mystery", "The Clockwork Vault", "Blackwood Manor — Basement",
            "Behind the fireplace stands a sunken stone chamber. A recent muddy footprint "
            "proves someone else searched this vault only days ago.",
            "Gather the break-in evidence and unlock the Vault Reliquary Safe.",
            "Chapter 1 complete! You recover a receipt pointing to the 1998 Private Archive.",
            "Vault Reliquary Safe",
            "A reinforced steel vault guarding Chapter 2's archive coordinates.",
            None, False,
            [
                _level_hotspot(
                    "l3_note", "Muddy Footprint & Cufflink", "clue", [180, 445, 195, 115],
                    "A gold cufflink engraved 'R.V.' rests beside wet red clay near the floor grate.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_cufflink_rv", clue_title="Gold Cufflink 'R.V.'",
                    clue_description="Dropped near the vault floor by someone matching Richard Vance's initials.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l3_lens", "Brass Magnifier", "item", [490, 360, 145, 110],
                    "Alexander's jeweler loupe makes micro-engraved dates effortless to read.",
                    sprite_key="objects/lens",
                    item_id="item_loupe", item_name="Brass Magnifier",
                    item_description="Reveals faint stamp dates on old receipts and ledgers.",
                ),
                _level_hotspot(
                    "l3_box", "Vault Reliquary Safe", "box", [880, 375, 210, 160],
                    "Unlock the five digits to claim the archive clearance seal.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        # --- CHAPTER 2: SECRETS OF THE PAST ---
        (
            4, 2, "Secrets of the Past", "The Private Archive", "Blackwood Holdings — 1998 Files",
            "Steel filing cabinets line a dim hallway. Folder #42 — 'Heart Expedition Funding' — "
            "has two stapled balance sheets with mismatched totals.",
            "Inspect the forged funding ledger and unlock the Audit Cabinet.",
            "Confirmed: 40,000 coins vanished right before the 1998 expedition sailed.",
            "Audit Strongbox",
            "Protected by a 5-digit financial audit lock.",
            None, False,
            [
                _level_hotspot(
                    "l4_ledger", "Forged Funding Ledger", "clue", [190, 385, 200, 130],
                    "Page 2 lists a secret wire of 40,000 to 'Meridian Syndicate' signed by R. Vance.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_forged_ledger", clue_title="Forged 1998 Ledger",
                    clue_description="Proves Richard Vance secretly wired expedition funds to a black-market syndicate.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l4_stamp", "Archive Stamp Card", "item", [530, 420, 155, 105],
                    "Entry pass for the Harbor Master's office across town.",
                    sprite_key="objects/letter",
                    item_id="item_harbor_pass", item_name="Harbor Office Pass",
                    item_description="Grants access to sealed 1998 maritime shipping logs.",
                ),
                _level_hotspot(
                    "l4_box", "Audit Strongbox", "box", [900, 390, 200, 150],
                    "Five digits lock the syndicate's telegram receipt.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            5, 2, "Secrets of the Past", "The Harbor Office", "Old Pier — Dockhouse 4",
            "Salt air hangs over dusty ledger shelves. The 1998 October logbook has three "
            "charred pages torn cleanly from the spine.",
            "Examine the burned harbor log and unlock the Dockmaster's Safe.",
            "A carbon copy survives: a lone skiff launched west at 23:15 — AFTER the storm!",
            "Dockmaster's Safe",
            "Contains the backup night-watch log from October 18, 1998.",
            None, False,
            [
                _level_hotspot(
                    "l5_log", "Burned Harbor Log", "clue", [175, 405, 195, 125],
                    "Soot stains show kerosene was poured over one entry: 'Skiff #7 departed 23:15.'",
                    sprite_key="objects/diary",
                    clue_id="clue_burned_log", clue_title="Skiff #7 Departure (23:15)",
                    clue_description="Someone erased proof that a small rescue boat sailed west after the beacon died.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l5_chart", "Tide Chart (1998)", "inspect", [500, 340, 175, 130],
                    "Low tide occurred at 23:00 — calm enough for a skilled captain to slip out.",
                    sprite_key="objects/map",
                ),
                _level_hotspot(
                    "l5_box", "Dockmaster's Safe", "box", [895, 405, 200, 145],
                    "Unlock the carbon copy archive to trace the telegraph wire.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            6, 2, "Secrets of the Past", "The Telegraph Room", "Mainland Station — Annex",
            "Rows of brass keys sit silent beside coiled paper tape. One strip from October 18 "
            "still lies tucked beneath the clock.",
            "Decode the storm telegraph strip and unlock the Dispatch Cabinet.",
            "Chapter 2 complete! Three suspect summons unlock Chapter 3.",
            "Dispatch Cabinet",
            "Guards the coded telegram ordering the beacon sabotaged.",
            None, False,
            [
                _level_hotspot(
                    "l6_wire", "Coded Telegraph Strip", "clue", [195, 390, 200, 120],
                    "Timestamped 21:40: 'CUT LANTERN BEFORE MIDNIGHT. COORDINATES DELIVERED.'",
                    sprite_key="objects/letter",
                    clue_id="clue_sabotage_wire", clue_title="Sabotage Telegram (21:40)",
                    clue_description="A telegram sent two hours before midnight ordered the cove beacon disabled.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l6_key", "Telegraph Brass Key", "item", [510, 430, 150, 100],
                    "Engraved with serial code '404'.",
                    sprite_key="objects/key",
                    item_id="item_signal_key", item_name="Telegraph Key #404",
                    item_description="Matches the transmitter panel inside Blackwood Lighthouse.",
                ),
                _level_hotspot(
                    "l6_box", "Dispatch Cabinet", "box", [900, 395, 200, 145],
                    "Crack the 5-digit station lock to summon the three suspects.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        # --- CHAPTER 3: THREE SUSPECTS ---
        (
            7, 3, "Three Suspects", "Vance Estate Parlor", "Interrogation — Richard Vance",
            "Crystal decanters glint beneath a stern chandelier. Richard Vance awaits you, "
            "checking his pocket watch with practiced irritation.",
            "Question Richard Vance, inspect his desk, and unlock his Travel Folio.",
            "Richard's alibi cracks! You recover the mainland shipping receipt to Blackwood Cove.",
            "Richard's Travel Folio",
            "Locked folio containing Richard's 1998 insurance and wire receipts.",
            "richard", False,
            [
                _level_hotspot(
                    "l7_suspect", "Speak with Richard Vance", "suspect", [520, 220, 185, 290],
                    "Confront Alexander's business partner about the 1998 ledger.",
                    sprite_key="objects/suspect_richard",
                    suspect_id="richard",
                ),
                _level_hotspot(
                    "l7_receipt", "Torn Insurance Receipt", "clue", [165, 420, 185, 115],
                    "Policy #884 was doubled on October 12, 1998 — six days before the storm.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_insurance_policy", clue_title="Doubled Policy (#884)",
                    clue_description="Richard quietly doubled Alexander's expedition policy six days before vanishing.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l7_box", "Richard's Travel Folio", "box", [900, 410, 195, 145],
                    "Unlock the brass folio lock to gather Richard's shipment log.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            8, 3, "Three Suspects", "Eleanor's Reading Room", "Interrogation — Eleanor Ward",
            "Framed star charts and neatly labeled notebooks cover every wall. Eleanor watches "
            "quietly as you step beside her desk.",
            "Speak with Eleanor Ward and unlock her Annotated Research Case.",
            "Eleanor trusts your casework and reveals the safe island landing chart.",
            "Research Case",
            "Eleanor's encrypted notebook protecting Alexander's cipher notes.",
            "eleanor", False,
            [
                _level_hotspot(
                    "l8_suspect", "Speak with Eleanor Ward", "suspect", [520, 220, 185, 290],
                    "Question Alexander's research assistant about the anonymous letter.",
                    sprite_key="objects/suspect_eleanor",
                    suspect_id="eleanor",
                ),
                _level_hotspot(
                    "l8_note", "Encrypted Bookmark", "clue", [170, 405, 185, 115],
                    "A slip reads: 'Shift every letter back by 3 to read the island gate.'",
                    sprite_key="objects/letter",
                    clue_id="clue_caesar_shift", clue_title="Cipher Hint: Shift Back 3",
                    clue_description="Alexander loved Caesar ciphers with a shift of 3 for his island locks.",
                    is_critical_clue=False,
                ),
                _level_hotspot(
                    "l8_box", "Research Case", "box", [900, 410, 195, 145],
                    "Unlock Eleanor's 5-digit case to acquire the cove landing map.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            9, 3, "Three Suspects", "Victor's Boathouse", "Interrogation — Victor Hale",
            "Coiled rope, sea salt, and old oars fill the weathered boathouse. Victor turns "
            "from the fogged harbor window as the floorboards creak.",
            "Speak with Victor Hale and unlock his Sea Chest.",
            "Chapter 3 complete! Victor's compass leads straight to the Hidden Island.",
            "Victor's Sea Chest",
            "An ironbound chest holding the nautical chart to Blackwood Cove.",
            "victor", False,
            [
                _level_hotspot(
                    "l9_suspect", "Speak with Victor Hale", "suspect", [520, 220, 185, 290],
                    "Ask Alexander's old friend why he burned the 1998 harbor log.",
                    sprite_key="objects/suspect_victor",
                    suspect_id="victor",
                ),
                _level_hotspot(
                    "l9_oar", "Scorched Brass Compass", "clue", [165, 425, 185, 115],
                    "Its needle points steady west toward Blackwood Cove, engraved 'S.S. Horizon.'",
                    sprite_key="objects/lens",
                    clue_id="clue_horizon_compass", clue_title="Horizon Escape Compass",
                    clue_description="Saved from the small rescue skiff that carried Alexander away alive.",
                    is_critical_clue=False,
                ),
                _level_hotspot(
                    "l9_box", "Victor's Sea Chest", "box", [900, 405, 195, 150],
                    "Unlock Victor's chest to chart your passage to Blackwood Island.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        # --- CHAPTER 4: HIDDEN ISLAND ---
        (
            10, 4, "Hidden Island", "The Wrecked Dock", "Blackwood Cove — North Shore",
            "Emerald surf laps against splintered pilings. A wooden crate stamped 'BLACKWOOD 1998' "
            "rests half-buried in smooth cove gravel.",
            "Search the shore wreckage and unlock the Waterproof Supply Box.",
            "Inside lies a dry flare pouch and notes describing a hidden lantern crawlspace.",
            "Waterproof Supply Box",
            "A sealed copper diving case untouched by 28 years of tide.",
            None, False,
            [
                _level_hotspot(
                    "l10_crate", "Cut Mooring Rope", "clue", [175, 420, 195, 115],
                    "The hemp line shows a clean knife cut — not storm fraying.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_cut_rope", clue_title="Sabotaged Mooring Line",
                    clue_description="A razor-clean blade cut proves the boat was sabotaged before launch.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l10_rope", "Brass Lantern Handle", "item", [495, 435, 155, 105],
                    "Fits the jammed hatch inside the lighthouse tower.",
                    sprite_key="objects/key",
                    item_id="item_lantern_lever", item_name="Lantern Hatch Lever",
                    item_description="Opens the hidden service hatch beneath the lighthouse lens.",
                ),
                _level_hotspot(
                    "l10_box", "Waterproof Supply Box", "box", [895, 405, 200, 150],
                    "Five weathered dials lock Alexander's island landing supplies.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            11, 4, "Hidden Island", "The Broken Lantern Room", "Blackwood Lighthouse",
            "Glass prisms catch faint moonlight around the dead beacon. Beneath the rusted "
            "power box lies a deliberately severed copper cable.",
            "Inspect the sabotaged beacon and unlock the Signal Junction Box.",
            "The cable cut matches Richard's 21:40 telegram order — and reveals a secret stairwell!",
            "Signal Junction Box",
            "Locks the mechanism lowering the ladder to the Sea Cave.",
            None, False,
            [
                _level_hotspot(
                    "l11_cable", "Severed Beacon Cable", "clue", [175, 380, 195, 125],
                    "Two copper wires were clipped cleanly with insulated pliers from a mainland kit.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_cut_cable", clue_title="Severed Beacon Wiring",
                    clue_description="Matches the 21:40 sabotage telegram sent the night of the storm.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l11_log", "2023 Caretaker Note", "clue", [485, 370, 175, 115],
                    "Recent handwriting dated 2023: 'The tide finally rests. Tell Eleanor I am sorry.'",
                    sprite_key="objects/letter",
                    clue_id="clue_note_2023", clue_title="Alexander's 2023 Note",
                    clue_description="Proof Alexander survived 1998 and lived peacefully on the island until 2023.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l11_box", "Signal Junction Box", "box", [900, 395, 195, 150],
                    "Unlock the 5-digit circuit panel to reveal the Sea Cave stairs.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            12, 4, "Hidden Island", "The Sea Cave", "Below the Lighthouse Cliffs",
            "Echoes ripple over an underground pool lit by turquoise reflections. Carved steps "
            "lead toward a bronze sea-door etched with the royal crest.",
            "Survey the carved sea-door and unlock the Tide Gate Mechanism.",
            "Chapter 4 complete! The bronze door groans open into the Sunken Chamber.",
            "Tide Gate Mechanism",
            "Ancient counterweights paired with Alexander's modern dial lock.",
            None, False,
            [
                _level_hotspot(
                    "l12_crest", "Royal Seal Engraving", "clue", [180, 360, 195, 130],
                    "Twin sapphire arcs surround the motto: 'Truth and Crown Travel Together.'",
                    sprite_key="objects/map",
                    clue_id="clue_royal_motto", clue_title="Motto of the Heart",
                    clue_description="Confirms the reliquary holds both treasure AND the royal archive ledger.",
                    is_critical_clue=False,
                ),
                _level_hotspot(
                    "l12_box", "Tide Gate Mechanism", "box", [895, 395, 200, 155],
                    "Solve the 5 locks to enter Chapter 5: Final Revelation.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        # --- CHAPTER 5: FINAL REVELATION ---
        (
            13, 5, "Final Revelation", "The Exile's Study", "Hidden Cliff Chamber",
            "Dry stone shelves hold twenty-five years of quiet journals. Warm lanterns once "
            "burned here while Alexander watched the sea safely out of reach.",
            "Read Alexander's final journal and unlock the Exile's Cipher Desk.",
            "You learn Alexander's full story — and claim half of the reliquary seal key.",
            "Exile's Cipher Desk",
            "Protects Alexander's final signed confession naming Richard Vance.",
            None, False,
            [
                _level_hotspot(
                    "l13_confession", "Alexander's Final Confession", "clue", [185, 385, 205, 125],
                    "Signed 2023: 'Richard sold our route. Victor saved my life. Eleanor held my truth.'",
                    sprite_key="objects/diary",
                    clue_id="clue_final_confession", clue_title="Alexander's 2023 Confession",
                    clue_description="Conclusive signed proof of Richard's sabotage, Victor's innocence, and Eleanor's loyalty.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l13_halfkey", "Sapphire Seal Half", "item", [505, 420, 160, 105],
                    "One half of the interlocking key to the Heart of the Kingdom.",
                    sprite_key="objects/key",
                    item_id="item_seal_half", item_name="Sapphire Seal Key",
                    item_description="Opens the final royal vault inside the Sunken Chamber.",
                ),
                _level_hotspot(
                    "l13_box", "Exile's Cipher Desk", "box", [900, 395, 200, 150],
                    "Five challenging locks protect the passage to the Vault.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            14, 5, "Final Revelation", "The Sunken Ledger Room", "Royal Archive Vault",
            "Marble pillars rise around a raised stone lectern. Water reflects golden mosaics "
            "as the ancient maritime ledger glimmers behind glass.",
            "Recover the Maritime Ledger and unlock the Tribunal Lockbox.",
            "The royal ledger is yours — only the Heart of the Kingdom remains!",
            "Tribunal Lockbox",
            "Secures the sealed court dossier exposing the Meridian Syndicate.",
            None, False,
            [
                _level_hotspot(
                    "l14_ledger", "Ancient Maritime Ledger", "clue", [185, 375, 210, 130],
                    "Matches Alexander's modern coordinates — authenticating the entire archive.",
                    sprite_key="objects/clue_doc",
                    clue_id="clue_royal_ledger", clue_title="The Sunken Maritime Ledger",
                    clue_description="Historical document proving rightful stewardship of the royal archive.",
                    is_critical_clue=True,
                ),
                _level_hotspot(
                    "l14_box", "Tribunal Lockbox", "box", [895, 395, 205, 150],
                    "Unlock the final dossier before naming the saboteur in Level 15.",
                    sprite_key="objects/box",
                ),
            ],
        ),
        (
            15, 5, "Final Revelation", "The Heart of the Kingdom", "Grand Finale Vault",
            "Candlelight sparkles off the Sapphire Reliquary perched on its obsidian pedestal. "
            "Before claiming it, decide whom to accuse — and prove your mastery.",
            "Place your final accusation, unlock the Reliquary, and reveal your ending!",
            "Case closed! Your evidence, decisions, and mastery determine your ending.",
            "The Heart Reliquary",
            "The ultimate 5-digit lock protecting The Heart of the Kingdom.",
            None, True,
            [
                _level_hotspot(
                    "l15_accuse_richard", "Accuse Richard Vance", "inspect", [120, 390, 200, 100],
                    "You formally name Richard Vance as the 1998 saboteur.",
                    decision_key="final_accusation", decision_value="richard",
                    sprite_key="objects/suspect_richard",
                ),
                _level_hotspot(
                    "l15_accuse_eleanor", "Accuse Eleanor Ward", "inspect", [350, 390, 200, 100],
                    "You formally name Eleanor Ward as the conspirator.",
                    decision_key="final_accusation", decision_value="eleanor",
                    sprite_key="objects/suspect_eleanor",
                ),
                _level_hotspot(
                    "l15_accuse_victor", "Accuse Victor Hale", "inspect", [580, 390, 200, 100],
                    "You formally name Victor Hale as the traitor.",
                    decision_key="final_accusation", decision_value="victor",
                    sprite_key="objects/suspect_victor",
                ),
                _level_hotspot(
                    "l15_box", "The Heart Reliquary", "box", [885, 375, 225, 175],
                    "Unlock all 5 final digits to claim the Heart and trigger your ending!",
                    sprite_key="objects/box",
                ),
            ],
        ),
    ]

    levels: list[dict[str, Any]] = []
    for (
        lid, cid, ctitle, title, sub, intro, obj, comp, btitle, bdesc, suspect, finale, spots
    ) in specs:
        levels.append({
            "level_id": lid,
            "chapter_id": cid,
            "chapter_title": ctitle,
            "title": title,
            "subtitle": sub,
            "background_key": f"backgrounds/room_{lid:02d}.png",
            "intro_text": intro,
            "objective_text": obj,
            "completion_text": comp,
            "box_title": btitle,
            "box_description": bdesc,
            "suspect_id": suspect,
            "is_finale": finale,
            "requires_clues_for_box": 1 if not finale else 0,
            "hotspots": spots,
        })
    return levels


def _q(
    qid: str,
    level_id: int,
    slot: int,
    category: str,
    fmt: str,
    diff: int,
    prompt: str,
    payload: dict[str, Any],
    hint: str,
    explanation: str,
    *,
    fixed: bool = False,
) -> dict[str, Any]:
    return {
        "id": qid,
        "level_id": level_id,
        "slot_index": slot,
        "category": category,
        "format": fmt,
        "difficulty": diff,
        "is_story_fixed": fixed,
        "prompt": prompt,
        "payload": payload,
        "hint": hint,
        "explanation": explanation,
    }


def build_questions() -> list[dict[str, Any]]:
    """Build 75 handcrafted escalating questions (5 per level across 15 levels)."""
    qs: list[dict[str, Any]] = []

    # --- LEVEL 1 (Difficulty 1) ---
    qs += [
        _q("q01_0", 1, 0, "Mystery Clue", "mcq", 1,
           "According to the wax-sealed letter found in the foyer, which year appears on the stamp?",
           {"options": ["1996", "1998", "2004", "2026"], "answer": "1998", "digit": "4"},
           "Re-read the Anonymous Letter clue in your Journal.",
           "The letter carries the stamp 1998-10-14 — four days before Alexander vanished.", fixed=True),
        _q("q01_1", 1, 1, "Logic & Math", "short_answer", 1,
           "Find the next number in the brass console sequence: 2, 6, 12, 20, ?",
           {"answer": "30", "digit": "3"},
           "Look at the gaps between consecutive terms: +4, +6, +8...",
           "The differences grow by 2 each step (+4, +6, +8, +10), so 20 + 10 = 30."),
        _q("q01_2", 1, 2, "Python", "predict_output", 1,
           "Predict the output of this Python snippet:",
           {"code": "x = 5\ny = 3\nprint(x * 2 + y)", "options": ["11", "13", "16", "10"], "answer": "13", "digit": "1"},
           "Multiplication happens before addition in Python.",
           "5 * 2 evaluates to 10, and 10 + 3 equals 13."),
        _q("q01_3", 1, 3, "English", "mcq", 1,
           "Choose the synonym that best matches 'clandestine' (as used in detective notes):",
           {"options": ["Public", "Secretive", "Careless", "Noisy"], "answer": "Secretive", "digit": "7"},
           "Think about how hidden meetings are described.",
           "'Clandestine' means kept secret or done secretly, especially for hidden motives."),
        _q("q01_4", 1, 4, "Computer Science", "mcq", 1,
           "Which data structure follows the LIFO (Last In, First Out) principle?",
           {"options": ["Queue", "Stack", "Array", "Hash Table"], "answer": "Stack", "digit": "9"},
           "Imagine a pile of diaries — you lift the top one first.",
           "A Stack pushes and pops from the top, so the last item added is the first removed."),
    ]

    # --- LEVEL 2 (Difficulty 1) ---
    qs += [
        _q("q02_0", 2, 0, "Mystery Clue", "mcq", 1,
           "Which compass bearing is circled on Alexander's Torn Treasure Map?",
           {"options": ["90° East", "180° South", "270° West", "360° North"], "answer": "270° West", "digit": "2"},
           "Inspect the Torn Treasure Map clue inside your Journal.",
           "Alexander circled Blackwood Cove at 270° West of the mainland pier.", fixed=True),
        _q("q02_1", 2, 1, "Logic & Math", "mcq", 1,
           "If 3 detectives examine 3 rooms in 3 minutes, how long do 9 detectives take for 9 rooms at the same pace?",
           {"options": ["1 minute", "3 minutes", "9 minutes", "27 minutes"], "answer": "3 minutes", "digit": "8"},
           "Each detective works on one room simultaneously.",
           "1 detective takes 3 minutes per room, so 9 detectives finish 9 rooms together in 3 minutes."),
        _q("q02_2", 2, 2, "Python", "code_write", 1,
           "Write a function `double_num(n)` that returns twice the value of `n`.",
           {
               "starter_code": "def double_num(n):\n    # return double of n\n    pass\n",
               "test_cases": [
                   {"call": "double_num(4)", "expected": 8},
                   {"call": "double_num(0)", "expected": 0},
                   {"call": "double_num(-3)", "expected": -6},
               ],
               "digit": "5",
           },
           "Use the `return` keyword with `n * 2`.",
           "`def double_num(n): return n * 2` passes every positive, zero, and negative test."),
        _q("q02_3", 2, 3, "Python", "find_error", 1,
           "Which line contains a syntax error in this snippet?",
           {"code": "1: items = ['map', 'diary', 'box']\n2: for item in items\n3:     print(item.upper())", "options": ["Line 1", "Line 2", "Line 3", "No error"], "answer": "Line 2", "digit": "6"},
           "Check the punctuation at the end of the `for` header.",
           "Line 2 is missing the required colon `:` after `for item in items`."),
        _q("q02_4", 2, 4, "General Knowledge", "mcq", 1,
           "How many bits make up 1 byte?",
           {"options": ["4", "8", "16", "32"], "answer": "8", "digit": "0"},
           "Standard ASCII characters fit in a single byte (0–255).",
           "1 byte equals 8 bits, capable of representing 2^8 = 256 distinct values."),
    ]

    # --- LEVEL 3 (Difficulty 2) ---
    qs += [
        _q("q03_0", 3, 0, "Mystery Clue", "mcq", 2,
           "Whose initials were engraved on the gold cufflink found near the vault grate?",
           {"options": ["A.B.", "E.W.", "V.H.", "R.V."], "answer": "R.V.", "digit": "7"},
           "Check the Muddy Footprint & Cufflink clue from the vault.",
           "The gold cufflink is engraved 'R.V.' — matching Richard Vance.", fixed=True),
        _q("q03_1", 3, 1, "Logic & Math", "short_answer", 2,
           "A safe's 3-digit code sums to 12. The first digit is double the third, and the middle digit is 3. What is the first digit?",
           {"answer": "6", "digit": "6"},
           "Let third = x, so 2x + 3 + x = 12.",
           "3x + 3 = 12 gives x = 3, so the first digit (2x) is 6 (code 6-3-3)."),
        _q("q03_2", 3, 2, "Python", "predict_output", 2,
           "What does this Python list slicing print?",
           {"code": "nums = [10, 20, 30, 40, 50]\nprint(nums[1:4])", "options": ["[10, 20, 30]", "[20, 30, 40]", "[20, 30, 40, 50]", "[10, 20, 30, 40]"], "answer": "[20, 30, 40]", "digit": "2"},
           "Remember start index is inclusive, stop index is exclusive.",
           "Indices 1, 2, and 3 contain 20, 30, and 40."),
        _q("q03_3", 3, 3, "SQL", "mcq", 2,
           "Which SQL clause filters rows *before* grouping occurs?",
           {"options": ["HAVING", "WHERE", "ORDER BY", "DISTINCT"], "answer": "WHERE", "digit": "4"},
           "HAVING filters groups; the other filters individual rows.",
           "WHERE filters individual records prior to GROUP BY aggregation."),
        _q("q03_4", 3, 4, "English", "mcq", 2,
           "Select the grammatically correct sentence:",
           {"options": [
               "Neither of the clues were helpful.",
               "Neither of the clues was helpful.",
               "Neither of the clue were helpful.",
               "Neither clues was helpful.",
           ], "answer": "Neither of the clues was helpful.", "digit": "1"},
           "'Neither' is grammatically singular when used with 'of the ...'.",
           "'Neither of the clues' takes the singular verb 'was'."),
    ]

    # --- LEVEL 4 (Difficulty 2) ---
    qs += [
        _q("q04_0", 4, 0, "Mystery Clue", "mcq", 2,
           "To whom did the forged 1998 ledger secretly wire 40,000 coins?",
           {"options": ["Royal Museum", "Meridian Syndicate", "Harbor Bank", "Blackwood Trust"], "answer": "Meridian Syndicate", "digit": "5"},
           "Review the Forged Funding Ledger clue in your Journal.",
           "Richard Vance wired 40,000 to the 'Meridian Syndicate' in 1998.", fixed=True),
        _q("q04_1", 4, 1, "Logic & Math", "short_answer", 2,
           "A 40,000 ledger balance shrinks by 25%. How many coins remain?",
           {"answer": "30000", "digit": "3"},
           "25% is one quarter of 40,000.",
           "25% of 40,000 is 10,000, leaving 40,000 - 10,000 = 30,000."),
        _q("q04_2", 4, 2, "Python", "code_write", 2,
           "Write a function `count_evens(nums)` returning how many even integers are in `nums`.",
           {
               "starter_code": "def count_evens(nums):\n    # return count of even numbers\n    pass\n",
               "test_cases": [
                   {"call": "count_evens([1, 2, 3, 4, 6])", "expected": 3},
                   {"call": "count_evens([1, 3, 5])", "expected": 0},
                   {"call": "count_evens([])", "expected": 0},
               ],
               "digit": "9",
           },
           "Check divisibility with `n % 2 == 0`.",
           "`return sum(1 for n in nums if n % 2 == 0)` handles empty lists and all integers cleanly."),
        _q("q04_3", 4, 3, "SQL", "sql_query", 2,
           "Query all clue titles from `clues` where `is_critical = 1`, sorted alphabetically by `title`.",
           {
               "schema_sql": (
                   "CREATE TABLE clues (id INT, title TEXT, is_critical INT);"
                   "INSERT INTO clues VALUES (1, 'Wax Seal', 1), (2, 'Torn Map', 0), (3, 'Audit Ledger', 1);"
               ),
               "expected_rows": [["Audit Ledger"], ["Wax Seal"]],
               "starter_code": "SELECT title\nFROM clues\n",
               "digit": "8",
           },
           "Use `WHERE is_critical = 1 ORDER BY title ASC`.",
           "Filtering `is_critical = 1` and ordering by `title` returns Audit Ledger, then Wax Seal."),
        _q("q04_4", 4, 4, "Computer Science", "mcq", 2,
           "What is the time complexity of binary search on a sorted list of n items?",
           {"options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"], "answer": "O(log n)", "digit": "2"},
           "Each step discards half of the remaining search range.",
           "Halving the search space each iteration yields logarithmic time: O(log n)."),
    ]

    # --- LEVEL 5 (Difficulty 2) ---
    qs += [
        _q("q05_0", 5, 0, "Mystery Clue", "mcq", 2,
           "At what time did Skiff #7 depart according to the burned harbor log?",
           {"options": ["21:40", "22:00", "23:15", "00:30"], "answer": "23:15", "digit": "5"},
           "Check the Burned Harbor Log clue in your Journal.",
           "The kerosene-stained entry revealed Skiff #7 sailed west at 23:15.", fixed=True),
        _q("q05_1", 5, 1, "Logic & Math", "mcq", 2,
           "If a ship departs at 23:15 and sails for 2 hours 35 minutes, when does it arrive?",
           {"options": ["01:40", "01:50", "02:00", "02:10"], "answer": "01:50", "digit": "1"},
           "Add 2 hours first (01:15), then 35 minutes.",
           "23:15 + 2h = 01:15; 01:15 + 35m = 01:50."),
        _q("q05_2", 5, 2, "Python", "predict_output", 2,
           "Predict the output of this dictionary lookup:",
           {"code": "d = {'a': 1, 'b': 2}\nprint(d.get('c', 9) + d['b'])", "options": ["KeyError", "2", "11", "10"], "answer": "11", "digit": "6"},
           "`.get(key, default)` avoids KeyError when a key is missing.",
           "`d.get('c', 9)` returns 9, and `d['b']` is 2, giving 11."),
        _q("q05_3", 5, 3, "OOP", "mcq", 2,
           "Which OOP concept allows `RoomScreen` and `PuzzleScreen` to share a `draw()` interface with different behaviors?",
           {"options": ["Encapsulation", "Polymorphism", "Serialization", "Normalization"], "answer": "Polymorphism", "digit": "4"},
           "Literally means 'many forms' under one shared contract.",
           "Polymorphism lets `ScreenManager` call `.draw()` on any `BaseScreen` subclass."),
        _q("q05_4", 5, 4, "English", "mcq", 2,
           "What is the best antonym for 'obscure'?",
           {"options": ["Hidden", "Clear", "Vague", "Dim"], "answer": "Clear", "digit": "9"},
           "Look for the word meaning easy to see or understand.",
           "'Obscure' means unclear or hidden; its opposite is 'Clear'."),
    ]

    # --- LEVEL 6 (Difficulty 3) ---
    qs += [
        _q("q06_0", 6, 0, "Mystery Clue", "mcq", 3,
           "What did the coded 21:40 telegram order done before midnight?",
           {"options": ["Burn the manor", "Cut the lantern beacon", "Sink the skiff", "Seal the bank"], "answer": "Cut the lantern beacon", "digit": "0"},
           "Check the Coded Telegraph Strip clue.",
           "The wire explicitly read: 'CUT LANTERN BEFORE MIDNIGHT.'", fixed=True),
        _q("q06_1", 6, 1, "Logic & Math", "short_answer", 3,
           "If A=1, B=2, ..., Z=26, what is the sum of the letters in 'CODE'?",
           {"answer": "27", "digit": "7"},
           "C=3, O=15, D=4, E=5.",
           "3 + 15 + 4 + 5 = 27."),
        _q("q06_2", 6, 2, "Python", "debug_code", 3,
           "Fix `safe_last(items)` so it returns the last element, or `None` if `items` is empty.",
           {
               "starter_code": "def safe_last(items):\n    if len(items) == 0:\n        return None\n    return items[len(items)]\n",
               "test_cases": [
                   {"call": "safe_last([10, 20, 30])", "expected": 30},
                   {"call": "safe_last(['only'])", "expected": "only"},
                   {"call": "safe_last([])", "expected": None},
               ],
               "digit": "3",
           },
           "Python lists are 0-indexed, so `len(items)` is off by 1.",
           "Change `items[len(items)]` to `items[-1]` (or `items[len(items) - 1]`)."),
        _q("q06_3", 6, 3, "Python", "predict_output", 3,
           "What does this comprehension output?",
           {"code": "res = [x * x for x in range(1, 5) if x % 2 == 1]\nprint(res)", "options": ["[1, 4, 9, 16]", "[1, 9]", "[4, 16]", "[1, 3]"], "answer": "[1, 9]", "digit": "8"},
           "Odd numbers in range(1, 5) are 1 and 3.",
           "Only 1 and 3 pass `x % 2 == 1`; squaring them produces `[1, 9]`."),
        _q("q06_4", 6, 4, "Computer Science", "mcq", 3,
           "Which protocol encrypts HTTP traffic using TLS?",
           {"options": ["FTP", "SMTP", "HTTPS", "DNS"], "answer": "HTTPS", "digit": "2"},
           "Look for the secure variant of HTTP.",
           "HTTPS wraps HTTP over TLS to protect data in transit."),
    ]

    # --- LEVEL 7 (Difficulty 3) ---
    qs += [
        _q("q07_0", 7, 0, "Mystery Clue", "mcq", 3,
           "How many days before the storm did Richard double insurance policy #884?",
           {"options": ["2 days", "6 days", "14 days", "30 days"], "answer": "6 days", "digit": "6"},
           "Check the Torn Insurance Receipt clue in Vance Estate Parlor.",
           "Policy #884 was doubled on October 12 — six days before the October 18 storm.", fixed=True),
        _q("q07_1", 7, 1, "Logic & Math", "mcq", 3,
           "Richard says 'Victor burned the log.' Victor says 'I hid Alexander's trail.' If exactly one is lying about Richard's innocence, who is guilty of sabotage?",
           {"options": ["Richard", "Victor", "Eleanor", "Cannot tell"], "answer": "Richard", "digit": "4"},
           "Victor's statement explains burning the log as protection, matching the forged ledger.",
           "Both physical clues (ledger + policy) implicate Richard, not Victor."),
        _q("q07_2", 7, 2, "Python", "predict_output", 3,
           "What does this recursive function return for `mystery(4)`?",
           {"code": "def mystery(n):\n    if n <= 1:\n        return 1\n    return n + mystery(n - 1)\nprint(mystery(4))", "options": ["4", "7", "10", "24"], "answer": "10", "digit": "1"},
           "Trace: 4 + 3 + 2 + 1.",
           "It sums integers from 1 to n, so `mystery(4)` returns 4 + 3 + 2 + 1 = 10."),
        _q("q07_3", 7, 3, "SQL", "sql_query", 3,
           "Count how many rows exist in `suspects` where `alibi_verified = 0` (alias isn't required).",
           {
               "schema_sql": (
                   "CREATE TABLE suspects (name TEXT, alibi_verified INT);"
                   "INSERT INTO suspects VALUES ('Richard', 0), ('Eleanor', 1), ('Victor', 1);"
               ),
               "expected_rows": [[1]],
               "starter_code": "SELECT COUNT(*)\nFROM suspects\n",
               "digit": "9",
           },
           "Add `WHERE alibi_verified = 0`.",
           "Only Richard has `alibi_verified = 0`, so the count is 1."),
        _q("q07_4", 7, 4, "General Knowledge", "mcq", 3,
           "Which HTTP status code indicates 'Unauthorized' (authentication required)?",
           {"options": ["200", "301", "401", "500"], "answer": "401", "digit": "5"},
           "4xx codes represent client errors; 404 is Not Found.",
           "401 means Unauthorized; 403 means Forbidden."),
    ]

    # --- LEVEL 8 (Difficulty 3) ---
    qs += [
        _q("q08_0", 8, 0, "Mystery Clue", "mcq", 3,
           "According to Eleanor's Encrypted Bookmark, how many positions back do you shift a Caesar cipher?",
           {"options": ["1", "2", "3", "5"], "answer": "3", "digit": "3"},
           "Inspect the Encrypted Bookmark clue.",
           "Alexander used a classic Caesar shift of 3 on his island gates.", fixed=True),
        _q("q08_1", 8, 1, "Logic & Math", "short_answer", 3,
           "Decode 'KHDUR' by shifting every letter BACK by 3 (e.g., D -> A). Wait — actually decode 'NH\u200bB' -> better: decode 'NH\u200bB'? No, decode 'NHB' shifted back 3!",
           {"answer": "KEY", "digit": "8"},
           "N->K, H->E, B wraps back 3 letters to Y.",
           "N(-3)=K, H(-3)=E, B(-3)=Y, spelling KEY."),
        _q("q08_2", 8, 2, "Python", "code_write", 3,
           "Write `is_palindrome(text)` returning True if `text` reads the same backward (case-insensitive).",
           {
               "starter_code": "def is_palindrome(text):\n    # return True or False\n    pass\n",
               "test_cases": [
                   {"call": "is_palindrome('Radar')", "expected": True},
                   {"call": "is_palindrome('level')", "expected": True},
                   {"call": "is_palindrome('clue')", "expected": False},
               ],
               "digit": "2",
           },
           "Lowercase `text`, then compare it to `text[::-1]`.",
           "`s = text.lower(); return s == s[::-1]` cleanly solves palindrome checks."),
        _q("q08_3", 8, 3, "OOP", "mcq", 3,
           "Why do we prefix internal attributes with `_` (like `self._items`) in Python?",
           {"options": ["Makes them read-only in hardware", "Signals encapsulation / internal use", "Deletes them on exit", "Speeds up loops"], "answer": "Signals encapsulation / internal use", "digit": "7"},
           "Python favors convention over strict compiler locks.",
           "A leading underscore warns callers that an attribute is internal implementation detail."),
        _q("q08_4", 8, 4, "English", "mcq", 3,
           "Choose the correctly spelled word:",
           {"options": ["Occurence", "Occurrence", "Occurance", "Ocurrence"], "answer": "Occurrence", "digit": "0"},
           "It has double 'c' and double 'r'.",
           "'Occurrence' is spelled O-C-C-U-R-R-E-N-C-E."),
    ]
    # Clean typo in Level 8 Q2 prompt immediately (no zero-width space!)
    qs[-4]["prompt"] = "Decode the Caesar-shifted clue 'NHB' by shifting each letter BACK by 3 (e.g., D -> A)."

    # --- LEVEL 9 (Difficulty 3) ---
    qs += [
        _q("q09_0", 9, 0, "Mystery Clue", "mcq", 3,
           "What vessel name is engraved on Victor's scorched brass compass?",
           {"options": ["S.S. Horizon", "S.S. Vance", "HMS Crown", "Lady Eleanor"], "answer": "S.S. Horizon", "digit": "9"},
           "Check the Scorched Brass Compass clue in Victor's Boathouse.",
           "The compass bears the engraving 'S.S. Horizon' — linked to Alexander's escape skiff.", fixed=True),
        _q("q09_1", 9, 1, "Logic & Math", "short_answer", 3,
           "A boat travels 24 km upstream in 4 hours and returns 24 km downstream in 2 hours. What is the boat's speed in still water (km/h)?",
           {"answer": "9", "digit": "9"},
           "Upstream speed = 6 km/h, downstream speed = 12 km/h. Average them.",
           "(6 + 12) / 2 = 9 km/h in still water (and current speed = 3 km/h)."),
        _q("q09_2", 9, 2, "Python", "find_error", 3,
           "Why does this function fail when called as `add_item('key')` twice?",
           {"code": "1: def add_item(item, bag=[]):\n2:     bag.append(item)\n3:     return bag", "options": ["Syntax error on line 1", "Mutable default argument shared across calls", "append returns None", "No error"], "answer": "Mutable default argument shared across calls", "digit": "5"},
           "Default list objects are created once when the function is defined.",
           "Using `bag=[]` shares the same list across calls; use `bag=None` instead."),
        _q("q09_3", 9, 3, "SQL", "mcq", 3,
           "Which JOIN returns all rows from the left table and matching rows from the right table?",
           {"options": ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "SELF JOIN"], "answer": "LEFT JOIN", "digit": "1"},
           "Unmatched right-side columns become NULL.",
           "LEFT JOIN preserves every row from the left table regardless of right matches."),
        _q("q09_4", 9, 4, "Computer Science", "mcq", 3,
           "Which data structure gives average O(1) lookup time by key?",
           {"options": ["Linked List", "Hash Map (dict)", "Binary Search Tree", "Queue"], "answer": "Hash Map (dict)", "digit": "4"},
           "Python's `dict` implements this structure.",
           "A Hash Map computes a bucket index from the key for average O(1) lookups."),
    ]

    # --- LEVEL 10 (Difficulty 4) ---
    qs += [
        _q("q10_0", 10, 0, "Mystery Clue", "mcq", 4,
           "What did the mooring rope at the Wrecked Dock reveal?",
           {"options": ["Storm fraying", "A clean knife cut", "Termite damage", "Brand new fibers"], "answer": "A clean knife cut", "digit": "2"},
           "Inspect the Cut Mooring Rope clue.",
           "The hemp rope was sliced cleanly with a blade — clear sabotage.", fixed=True),
        _q("q10_1", 10, 1, "Logic & Math", "short_answer", 4,
           "How many distinct 2-letter codes can be formed using the letters A, B, C, D without repetition?",
           {"answer": "12", "digit": "2"},
           "4 choices for the first letter × 3 choices for the second.",
           "Permutations P(4, 2) = 4 × 3 = 12 distinct 2-letter codes."),
        _q("q10_2", 10, 2, "Python", "code_write", 4,
           "Write `second_largest(nums)` returning the second largest *unique* integer in `nums`.",
           {
               "starter_code": "def second_largest(nums):\n    # assume at least 2 unique numbers\n    pass\n",
               "test_cases": [
                   {"call": "second_largest([3, 1, 4, 4, 2])", "expected": 3},
                   {"call": "second_largest([10, 20])", "expected": 10},
                   {"call": "second_largest([-5, -1, -3])", "expected": -3},
               ],
               "digit": "7",
           },
           "Deduplicate with `set(nums)`, sort it, and take index `-2`.",
           "`return sorted(set(nums))[-2]` handles duplicates and negative numbers cleanly."),
        _q("q10_3", 10, 3, "Python", "predict_output", 4,
           "Predict what Python prints:",
           {"code": "a = [1, 2]\nb = a\nb.append(3)\nprint(len(a))", "options": ["1", "2", "3", "Error"], "answer": "3", "digit": "3"},
           "`b = a` copies the reference, not the list itself.",
           "Both `a` and `b` point to the same list object, so appending via `b` mutates `a` too."),
        _q("q10_4", 10, 4, "General Knowledge", "mcq", 4,
           "Which ACID property guarantees a database save either fully succeeds or fully rolls back?",
           {"options": ["Atomicity", "Consistency", "Isolation", "Durability"], "answer": "Atomicity", "digit": "6"},
           "Think 'all-or-nothing' like an indivisible atom.",
           "Atomicity ensures partial writes never leave the database corrupted."),
    ]

    # --- LEVEL 11 (Difficulty 4) ---
    qs += [
        _q("q11_0", 11, 0, "Mystery Clue", "mcq", 4,
           "What year appears on Alexander's caretaker note inside the lighthouse?",
           {"options": ["1998", "2008", "2023", "2026"], "answer": "2023", "digit": "3"},
           "Review the 2023 Caretaker Note clue.",
           "Dated 2023, it proves Alexander survived 1998 and stayed safe in exile.", fixed=True),
        _q("q11_1", 11, 1, "Logic & Math", "short_answer", 4,
           "A lighthouse flashes every 6 seconds and a bell tolls every 8 seconds. If both fire together at t=0, after how many seconds do they next coincide?",
           {"answer": "24", "digit": "4"},
           "Find the Least Common Multiple (LCM) of 6 and 8.",
           "LCM(6, 8) = 24 seconds."),
        _q("q11_2", 11, 2, "Python", "predict_output", 4,
           "What is the output of this `try/finally` block?",
           {"code": "def f():\n    try:\n        return 'A'\n    finally:\n        return 'B'\nprint(f())", "options": ["A", "B", "AB", "None"], "answer": "B", "digit": "8"},
           "`finally` always executes before a function finishes returning.",
           "The `return 'B'` inside `finally` overrides `return 'A'`."),
        _q("q11_3", 11, 3, "SQL", "sql_query", 4,
           "Compute the total `amount` from `transfers` grouped by `sender`, showing only `sender` and total for `'Richard'`.",
           {
               "schema_sql": (
                   "CREATE TABLE transfers (sender TEXT, amount INT);"
                   "INSERT INTO transfers VALUES ('Richard', 15000), ('Richard', 25000), ('Eleanor', 500);"
               ),
               "expected_rows": [["Richard", 40000]],
               "starter_code": "SELECT sender, SUM(amount)\nFROM transfers\n",
               "digit": "1",
           },
           "Use `WHERE sender = 'Richard' GROUP BY sender`.",
           "Richard's two transfers sum to 40,000."),
        _q("q11_4", 11, 4, "English", "mcq", 4,
           "Which word best describes someone who refuses to reveal a sworn secret even under suspicion?",
           {"options": ["Garrulous", "Reticent", "Frivolous", "Verbose"], "answer": "Reticent", "digit": "5"},
           "Victor Hale spoke very little for 28 years.",
           "'Reticent' means not revealing one's thoughts or secrets readily."),
    ]

    # --- LEVEL 12 (Difficulty 4) ---
    qs += [
        _q("q12_0", 12, 0, "Mystery Clue", "mcq", 4,
           "What motto is carved into the Sea Cave's royal seal?",
           {"options": [
               "Fortune Favors Silence",
               "Truth and Crown Travel Together",
               "Beware the Rising Tide",
               "One Key Rules All",
           ], "answer": "Truth and Crown Travel Together", "digit": "7"},
           "Check the Royal Seal Engraving clue.",
           "The motto hints that the reliquary pairs the sapphire crown seal with historical truth.", fixed=True),
        _q("q12_1", 12, 1, "Logic & Math", "short_answer", 4,
           "What is the sum of the first 10 positive integers (1 + 2 + ... + 10)?",
           {"answer": "55", "digit": "5"},
           "Use Gauss's formula: n * (n + 1) / 2.",
           "10 * 11 / 2 = 55."),
        _q("q12_2", 12, 2, "Python", "debug_code", 4,
           "Fix `freq_map(words)` so it counts each word correctly without raising KeyError.",
           {
               "starter_code": "def freq_map(words):\n    counts = {}\n    for w in words:\n        counts[w] += 1\n    return counts\n",
               "test_cases": [
                   {"call": "freq_map(['a', 'b', 'a'])", "expected": {"a": 2, "b": 1}},
                   {"call": "freq_map([])", "expected": {}},
               ],
               "digit": "9",
           },
           "Use `counts.get(w, 0) + 1`.",
           "Replacing `counts[w] += 1` with `counts[w] = counts.get(w, 0) + 1` prevents KeyError."),
        _q("q12_3", 12, 3, "Computer Science", "mcq", 4,
           "In Big-O notation, what is the worst-case time complexity of Merge Sort?",
           {"options": ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"], "answer": "O(n log n)", "digit": "4"},
           "Merge Sort always splits evenly and merges in linear time.",
           "Even in worst case, Merge Sort runs in O(n log n) time."),
        _q("q12_4", 12, 4, "SQL", "mcq", 4,
           "Why must user input NEVER be concatenated directly into SQL strings?",
           {"options": ["Makes queries uppercase", "Risks SQL injection attacks", "Disables indexes forever", "Breaks UTF-8 fonts"], "answer": "Risks SQL injection attacks", "digit": "0"},
           "Always use `?` placeholders in sqlite3.",
           "Parameterized queries separate SQL code from data, preventing SQL injection."),
    ]

    # --- LEVEL 13 (Difficulty 5) ---
    qs += [
        _q("q13_0", 13, 0, "Mystery Clue", "mcq", 5,
           "In Alexander's 2023 signed confession, who actually saved his life?",
           {"options": ["Richard Vance", "Victor Hale", "A harbor clerk", "The syndicate"], "answer": "Victor Hale", "digit": "8"},
           "Read Alexander's Final Confession clue carefully.",
           "Alexander wrote: 'Richard sold our route. Victor saved my life. Eleanor held my truth.'", fixed=True),
        _q("q13_1", 13, 1, "Logic & Math", "short_answer", 5,
           "In a group of 5 people, everyone shakes hands with everyone else exactly once. How many handshakes happen?",
           {"answer": "10", "digit": "0"},
           "Use n * (n - 1) / 2.",
           "5 * 4 / 2 = 10 unique handshakes."),
        _q("q13_2", 13, 2, "Python", "code_write", 5,
           "Write `two_sum_indices(nums, target)` returning a tuple `(i, j)` with `i < j` whose values add up to `target`.",
           {
               "starter_code": "def two_sum_indices(nums, target):\n    # return (i, j) with nums[i] + nums[j] == target\n    pass\n",
               "test_cases": [
                   {"call": "list(two_sum_indices([2, 7, 11, 15], 9))", "expected": [0, 1]},
                   {"call": "list(two_sum_indices([3, 2, 4], 6))", "expected": [1, 2]},
               ],
               "digit": "6",
           },
           "Track seen numbers and their indices in a dictionary `seen = {}`.",
           "A hash map solves Two Sum in O(n) single pass."),
        _q("q13_3", 13, 3, "Python", "predict_output", 5,
           "What does `sorted(['bb', 'a', 'ccc'], key=len)` evaluate to?",
           {"code": "print(sorted(['bb', 'a', 'ccc'], key=len))", "options": ["['a', 'bb', 'ccc']", "['bb', 'a', 'ccc']", "['ccc', 'bb', 'a']", "Error"], "answer": "['a', 'bb', 'ccc']", "digit": "2"},
           "The `key=len` function sorts strings from shortest to longest.",
           "Lengths are 1, 2, 3 -> `['a', 'bb', 'ccc']`."),
        _q("q13_4", 13, 4, "Computer Science", "mcq", 5,
           "Which traversal of a Binary Search Tree visits keys in sorted ascending order?",
           {"options": ["Pre-order", "In-order", "Post-order", "Level-order"], "answer": "In-order", "digit": "4"},
           "Visit Left -> Node -> Right.",
           "In-order traversal visits smaller left subtrees before root and right subtrees."),
    ]

    # --- LEVEL 14 (Difficulty 5) ---
    qs += [
        _q("q14_0", 14, 0, "Mystery Clue", "mcq", 5,
           "What does the Sunken Maritime Ledger authenticate?",
           {"options": [
               "Richard's innocence",
               "Rightful stewardship of the royal archive",
               "A bank loan from 2026",
               "The storm forecast",
           ], "answer": "Rightful stewardship of the royal archive", "digit": "5"},
           "Review The Sunken Maritime Ledger clue.",
           "Paired with the sapphire seal, the ledger authenticates the coastal royal archive.", fixed=True),
        _q("q14_1", 14, 1, "Logic & Math", "short_answer", 5,
           "What is the probability (as a percentage, digits only) of rolling a sum of 7 on two fair 6-sided dice? Round to nearest integer.",
           {"answer": "17", "digit": "7"},
           "6 out of 36 outcomes sum to 7.",
           "6/36 = 1/6 ≈ 16.67%, which rounds to 17%."),
        _q("q14_2", 14, 2, "Python", "code_write", 5,
           "Write `flatten_once(matrix)` turning a 2D list like `[[1, 2], [3]]` into `[1, 2, 3]`.",
           {
               "starter_code": "def flatten_once(matrix):\n    # return flattened list\n    pass\n",
               "test_cases": [
                   {"call": "flatten_once([[1, 2], [3, 4], [5]])", "expected": [1, 2, 3, 4, 5]},
                   {"call": "flatten_once([[], [7]])", "expected": [7]},
               ],
               "digit": "3",
           },
           "Use nested comprehension: `[x for row in matrix for x in row]`.",
           "Iterating row by row flattens one nesting level cleanly in O(N) time."),
        _q("q14_3", 14, 3, "SQL", "sql_query", 5,
           "Find the `name` of the vault artifact with the highest `value` in `artifacts`.",
           {
               "schema_sql": (
                   "CREATE TABLE artifacts (name TEXT, value INT);"
                   "INSERT INTO artifacts VALUES ('Compass', 300), ('Heart Seal', 9500), ('Ledger', 4200);"
               ),
               "expected_rows": [["Heart Seal"]],
               "starter_code": "SELECT name\nFROM artifacts\n",
               "digit": "9",
           },
           "Use `ORDER BY value DESC LIMIT 1`.",
           "Ordering descending by value and limiting to 1 returns `Heart Seal`."),
        _q("q14_4", 14, 4, "OOP", "mcq", 5,
           "In SOLID principles, what does the 'S' stand for?",
           {"options": ["Static Typing", "Single Responsibility Principle", "Secure Encapsulation", "Shared Inheritance"], "answer": "Single Responsibility Principle", "digit": "1"},
           "Each class should have one clear reason to change.",
           "Single Responsibility keeps modules cohesive, testable, and maintainable."),
    ]

    # --- LEVEL 15 (Difficulty 5 — FINALE) ---
    qs += [
        _q("q15_0", 15, 0, "Mystery Clue", "mcq", 5,
           "Final Verdict: Who orchestrated the 1998 betrayal and beacon sabotage?",
           {"options": ["Richard Vance", "Eleanor Ward", "Victor Hale", "Alexander Blackwood"], "answer": "Richard Vance", "digit": "9"},
           "Combine the forged ledger, doubled policy, telegram, and Alexander's 2023 confession.",
           "Every decisive clue points to Richard Vance; Victor protected Alexander and Eleanor summoned you.", fixed=True),
        _q("q15_1", 15, 1, "Logic & Math", "short_answer", 5,
           "What is the 8th Fibonacci number if the sequence starts 1, 1, 2, 3, 5, 8, ...?",
           {"answer": "21", "digit": "1"},
           "Continue: 6th=8, 7th=13, 8th=?",
           "1, 1, 2, 3, 5, 8, 13, 21."),
        _q("q15_2", 15, 2, "Python", "code_write", 5,
           "Write `is_anagram(a, b)` returning True if strings `a` and `b` are anagrams (ignore spaces and case).",
           {
               "starter_code": "def is_anagram(a, b):\n    # return True or False\n    pass\n",
               "test_cases": [
                   {"call": "is_anagram('Listen', 'Silent')", "expected": True},
                   {"call": "is_anagram('Heart Seal', 'Earth Sale')", "expected": True},
                   {"call": "is_anagram('Map', 'Key')", "expected": False},
               ],
               "digit": "8",
           },
           "Strip spaces, lowercase, and compare `sorted(...)` of both strings.",
           "Comparing sorted non-space lowercased characters checks exact letter multiplicity."),
        _q("q15_3", 15, 3, "Python", "predict_output", 5,
           "What does this Python snippet print?",
           {"code": "def outer(x):\n    return lambda y: x + y\nadd5 = outer(5)\nprint(add5(7))", "options": ["5", "7", "12", "Error"], "answer": "12", "digit": "4"},
           "This is a closure capturing `x = 5`.",
           "`add5` remembers `x = 5`, so `add5(7)` evaluates to 5 + 7 = 12."),
        _q("q15_4", 15, 4, "Computer Science", "mcq", 5,
           "Why should untrusted player-submitted Python code NEVER run via raw `exec()` inside the main game process?",
           {"options": [
               "It runs too quickly",
               "It can crash, freeze, or access files/OS outside the game",
               "Python forbids exec() in functions",
               "It disables Pygame colors",
           ], "answer": "It can crash, freeze, or access files/OS outside the game", "digit": "7"},
           "Think about infinite loops, imports like `os`, and memory/file access.",
           "Always validate via AST and isolate execution in a restricted subprocess with timeouts."),
    ]

    return qs


def main() -> None:
    levels = build_levels()
    for lvl in levels:
        out_dir = LEVELS_DIR / f"chapter_{lvl['chapter_id']}"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"level_{lvl['level_id']:02d}.json"
        path.write_text(json.dumps(lvl, indent=2), encoding="utf-8")

    QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)
    questions = build_questions()
    q_path = QUESTIONS_DIR / "questions_bank.json"
    q_path.write_text(json.dumps(questions, indent=2), encoding="utf-8")

    print(f"Wrote {len(levels)} level JSON files and {len(questions)} questions to {q_path}")


if __name__ == "__main__":
    main()
