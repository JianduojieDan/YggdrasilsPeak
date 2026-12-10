# Yggdrasil's Peak — Project North Star (`GEMINI.md`)

> Always read this file first. Keep every session focused, lightweight, and free of over-engineering.

---

## 1. Identity & Locked Vision (Final — Do Not Flip-Flop)
- **Project**: *Yggdrasil's Peak* — UE 5.8 solo senior thesis (May 2027 defense) + **Free release** (Steam / itch.io / Epic) as a completed portfolio title.
- **Worldview**: 1:1 real Mount Everest DEM + **500 m–1 km colossal World Tree** at the summit (visible from afar) + **poetic Nine Realms weather/sky anomalies** (`Config/RealmLooks.json`, `RealmSky.cpp`). Reuse all existing World Tree, Realm, compass, and emblem assets.
- **Thesis Core**:
  - Real DEM geodata pipeline (`base_map`, 27.7 km route, Dingboche 4,334 m → Summit 8,849 m).
  - Calibrated real-time high-altitude physiology (`USurvivalComponent`, West 1996 + Severinghaus 1979 + Grocott 2009, `Tools/Thesis/physio_model.py`, `UYggTelemetryComponent`).
  - AI Virtual Climber strategy optimization vs. real Everest statistics (RQ2) + March player study (RQ3).
- **Playable Experience Target**:
  - **~2 hours clean run** (3–4 hours with mistakes, recovery camps, and retries).
  - Human campaign **starts at Everest Base Camp** (skipping the long flat Dingboche trek; Dingboche stays in `base_map` for thesis DEM & Virtual Climber runs).
  - **Zero close-up acted NPCs** (Chapter 1 NPCs, MetaHuman/Meshy franken-rigs, custom garments, and 12-chapter cutscenes stay **frozen**, not deleted).
  - **Core *Cairn*-lite gameplay tension**:
    1. Surface route reading (auto-mapped by slope/material: deep snow = safe/draining, blue ice = fast/slippery, exposed rock = windy/cold + select snow bridges).
    2. **Limited Ice Screws** (simple placed mini-checkpoints; slip failure pulls back to last screw with stamina/health/time cost — **no rope physics**).
    3. **Slip & Ice-Axe Self-Arrest** + **Ladder clip/balance wobble** (jumar rhythm only if time allows).
    4. **Camp Loop**: melt snow, sleep to acclimatize ("climb high, sleep low"), manage oxygen flow in Death Zone, end with a **1-page Physiology & Route Debrief**.
  - **Companionship without NPCs**: 30–40 terse radio lines (subtitles + clicks during dev; batch-generated offline via ElevenLabs + 300–3,400 Hz radio filter before release) + environmental traces (distant headlamp cards, abandoned camps/notes, warm tent contrast).

---

## 2. Anti-Over-Engineering Rules (Standing Law)
1. **Simplest UE-native solution first.** Prefer minimal, explicit code over frameworks, multi-tool pipelines, or "clever" auto-adjusting black boxes. Never rewrite working systems unless broken beyond repair.
2. **One small playable step per day.** Keep diffs small; verify in-game with the user; `git commit` to freeze before starting the next thing.
3. **Read code on demand.** Never burn quota scanning the whole codebase; read only the 2–3 files relevant to today's task.
4. **Prototype mechanics in `L_ClimbGym` first (half-day), then verify on real Everest steep slopes the same day.**
5. **Visuals & feel are the user's call.** Inspect screenshots directly (multimodal vision) before claiming visual fixes. Keep ≥ 60 fps at 1080p High.
6. **Safety**: Never run bulk auto-repositioning scripts blindly on thousands of actors. Downloads go into `F:\UE_project\YggdrasilsPeak\Downloads\` only after user approval (never `C:`).

---

## 3. Environment, Tools & Build Commands
- **Local repo (full assets)**: `F:\UE_project\YggdrasilsPeak` (commit on local `main`; **never push `main`** — LFS quota full).
- **GitHub code/docs mirror**: `F:\UE_project\YggdrasilsPeak_github` (sync `Source`, `Config`, `Docs`, `Tools`, `.uproject`, `GEMINI.md`, then `git -C F:\UE_project\YggdrasilsPeak_github push origin github-code:main`).
- **UE 5.8 C++ Build** (close Editor & game first):
  `E:\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat YggdrasilsPeakEditor Win64 Development -Project=F:\UE_project\YggdrasilsPeak\YggdrasilsPeak.uproject -WaitMutex -NoHotReload`
- **UE 5.8 Editor Connection**:
  - **Unreal MCP** (built-in `ModelContextProtocol` plugin): `http://127.0.0.1:8000/mcp` (configured in `C:\Users\danji\.gemini\config\mcp_config.json`).
  - **Editor Python Remote Execution**: `python -I F:\UE_project\YggdrasilsPeak\Tools\RoutePlanning\uepy.py <script.py>` (never put `.py` in the first comment lines of a script).
- **Key Source Paths**: `Source/YggdrasilsPeak/Survival/` (physiology, telemetry, HUD, view rig, bots), `Config/RealmLooks.json`, `Tools/Thesis/` (`physio_model.py`, `plot_session.py`), `Tools/Art/` (`shot.ps1`, `perf_run.ps1`).

---

## 4. Immediate Sprint: Dec 17 Live Playable Interim Demo (2026-12-10 → 2026-12-17)
- **Deliverable**: Rock-solid **live playable demo** (+ backup 3–5 min video & physiology calibration/telemetry charts).
- **Hard Freeze until Dec 18**: No Chapter 1 NPC/story edits; **no 185-tile full terrain seam rebuild**; no brand-new climbing subsystems.
- **Daily Checklist (1 small win/day)**:
  - [ ] **12-10 (Day 1)**: Launch current build, hand-test & lock the exact 5-min demo path (**Hero**: South Col → Summit with World Tree & Realms + **300 m Base Camp / Icefall showcase pocket**).
  - [ ] **12-11 (Day 2)**: Finish **A2 Physiology tuning** (fix over-cold 33 °C summit target, verify `ygg.Physio.Sweep` vs `physio_model.py` & Grocott 2009, export clean thesis charts).
  - [ ] **12-12 (Day 3)**: **Icefall blue-ice material & lighting pass** (snow `<35°`, deep translucent blue ice sides, angled light) + verify clean collision in the 300 m showcase pocket.
  - [ ] **12-13 (Day 4)**: Polish only visible demo-path blockers (calm excessive `M_PP_Body` frost/fringe if obscuring view, confirm camp-jump & HUD readability).
  - [ ] **12-14 (Day 5)**: Clean **Win64 packaged build** + full cold-start walkthrough & 60 fps check.
  - [ ] **12-15 (Day 6)**: Record 3–5 min backup video + bundle all telemetry & physiology figures.
  - [ ] **12-16 (Day 7)**: Live demo dress rehearsal + buffer.
  - [ ] **12-17**: Interim Demo presentation.

---

## 5. Post-Interim Roadmap (Jan – May 2027)
- **Jan 2027**: `L_ClimbGym` → Slip & Ice-Axe Self-Arrest → Limited Ice Screws → Ladder wobble → Camp sleep/acclimatization loop → Full tile-seam rebuild (`Tile_Seam_Rebuild_Plan.md`).
- **Feb 2027**: AI Virtual Climber & real-data comparison (Thesis RQ2) + 30–40 line Radio/Note system + 1-page Physiology Debrief.
- **Mar 2027**: Sound/music pass + Free Playtest (itch.io / Steam) serving as the 10–20 player thesis study (RQ3).
- **Apr – May 2027**: Fix playtest bugs, finalize summit ending, thesis writing & May defense, **Free v1.0 release**.
