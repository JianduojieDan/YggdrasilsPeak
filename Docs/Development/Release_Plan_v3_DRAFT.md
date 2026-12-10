# Release plan v3: Early Access on Steam before the defense

**Draft for your approval.** Written 2026-12-07. Once you approve it, it replaces `Development_Plan.md` (v2.0, 13 Nov).
Your decisions are collected in section 11. Nothing in this plan has been built yet.

---

## 0. The plan on one page

- **Goal.** Release the game on Steam in **Early Access on Thursday 15 April 2027**. That is before the defense, so
  your thesis can use data from real players.
- **The game.** One player climbs the real, 1:1 Everest from Base Camp to the summit and back. The player's body runs
  on real high-altitude physiology. You plan acclimatisation, carry your oxygen up, read the weather, and decide when
  to turn back. Each season's weather is different. **No cutscenes, no acted NPCs, no voice acting.** The mountain
  and the body make the story.
- **The thesis and the game are the same thing.** The physiology model is the core of the game (RQ1). The AI
  "virtual climber" plays the same expedition loop (RQ2). Players' decisions are the player data (RQ3).
- **Most of the mountain is already built.** That includes the terrain, the route, the camps, the ropes, snow,
  weather, body effects, HUD, menus, sound system, data logger and robots. What is still missing is the
  **expedition loop**: days, sleep, acclimatisation, supplies, forecasts, illness, debrief. After that comes climbing
  feel, polish, and Steam itself.
- **You work 10 hours a day.** That changes the split. You take playtesting, store page, marketing, visual
  placement, sound picks, translation checks and the thesis text. I take code, systems, tools, builds, data and
  fixes. Section 6 says what you do each day.
- **It fits, with almost no slack.** Section 7 has the numbers and the order in which we cut if we fall behind.

---

## 1. Dates

| When | What | Who |
|---|---|---|
| **By Sun 13 Dec** | Steamworks account: Steam Direct fee **$100**, identity, tax form, bank. This starts Valve's 30-day wait for a first game. | You |
| Mon 14 Dec | Interim package ready (build, video, figures, report drafts) | Me |
| **Thu 17 / Fri 18 Dec** | **Thesis interim** | You present |
| **Sun 31 Jan** | **First full expedition playable**, rough: Base Camp → rotations → summit → back, with a debrief | Me; you test daily |
| Fri 22 Jan | Store page sent to Valve for review (name, text, capsule art, 5+ screenshots, trailer v1) | You lead, I supply shots and capture |
| **About Mon 1 Feb** | **Store page "Coming Soon" goes live** and wishlists start (Valve requires 2 weeks minimum; we give it 10) | — |
| **Mon 1 Mar** | **Feature complete.** **Steam Playtest opens** (free sign-up on the store page). This build is also the title-demo build. | Me; you run the community |
| March (date TBD) | **Title demonstration** | You |
| Sun 28 Mar | Content locked: after this only fixes | Both |
| Thu 1 Apr | Release build sent to Valve for review; Early Access Q&A filled in | You submit, I build |
| **Thu 15 Apr** | **Early Access release** | — |
| April (date TBD) | Pre-defense, with Playtest data | You |
| May (date TBD) | **Defense**, with Playtest and Early Access data | You |
| End of May | Graduation | — |

If we slip, the release can move to **Thu 29 Apr** and still come before a May defense. That is the only buffer.

---

## 2. The game (Early Access version 1)

### 2.1 Pitch
*"Climb the real Everest. Every metre of the mountain comes from real elevation data, and every breath comes from
real physiology. Plan your acclimatisation, carry your oxygen up, read the weather, and decide when to turn back.
Most climbers who die on Everest die on the way down."*

### 2.2 Three pillars
1. **The real mountain.** A 1:1 Everest built from a real elevation model, on the real South Col route: Khumbu Icefall,
   Western Cwm, Lhotse Face, South Col, Balcony, South Summit, Hillary Step.
2. **The real body.** Blood oxygen, heart rate, core temperature, exhaustion and acclimatisation, all from published
   science. You **feel** them (vision, breath, heartbeat, frost, shaking) and you **manage** them.
3. **Your decisions write the story.** Weather, oxygen, rest, illness and turnaround time all collide, so every
   expedition turns out differently. Nothing is scripted.

### 2.3 Loops, smallest first
| Loop | Length | What happens |
|---|---|---|
| **Step** | seconds | Footing, pace (steady or push), breathing, clipping into the rope, ladders, the ice axe. The body answers right away. |
| **Leg** | 15–40 min | One camp to the next. Pack (weight against supplies), read the weather, go. Time the Icefall for the cold hours. Arrive, or turn back. **Arriving at camp is the reward**: tent, stove, sleep. |
| **Expedition** | 6–10 h, over several sessions | A season from 1 April until the monsoon arrives (late May; the date varies each season). Climb high and sleep low to acclimatise, stock the high camps with oxygen, wait for a weather window, push for the summit at night, get down alive. Ends with a **debrief**. |
| **Season to season** | replay | Each new season brings new weather and conditions. There are three modes (2.6), records, and Steam achievements. |

### 2.4 What the player does
Walk and set the pace, rest, clip into fixed ropes, cross ladders, climb ropes with an ascender, stop a slip with the
ice axe. Pack loads, leave oxygen bottles at camps, melt snow, eat and drink, sleep. Read the forecast, talk to Base
Camp on the radio (text), use bottled oxygen and set its flow, take medicine. Turn back.

**Known legs can be skipped.** Once you have walked a leg, later trips over it can be fast-forwarded. The body model
runs over the skipped time, so the cost is real, and you get a short summary. This avoids walking the same Icefall
four times. The skip uses the same fast simulation as the virtual climber.

### 2.5 Not alone, without NPCs
- **Base Camp radio** (text): forecasts, check-ins, advice, worry when you are late.
- **Traces of other teams**: their tents at the camps, footprints, ropes, gear left behind, and lines of headlamps
  above you at night (cheap light cards, no people). Other teams talk on the radio as text.
- No animated people in version 1. Climbers seen from far away can come in a later update.

### 2.6 Failure and modes
| Mode | What happens on death |
|---|---|
| **Guided** | You wake at the last camp. You lose two days of the season and keep a lasting mark (for example frostbite makes clipping slower). |
| **Expedition** (default) | One life per expedition. Death ends the season and goes straight to the debrief. |
| **Purist** | No bottled oxygen and no forecast. For experts. |

### 2.7 The debrief
After every expedition, whether it ended at the summit, with turning back, or with death, you get your track on the
map, your altitude, blood oxygen and heart rate over the days, your key decisions, and what ended it. Players love
seeing their own story as data, and it can be shared as an image. This is also the thesis data. It is built on the data
logger we already have.

### 2.8 The myth, only through the body
The realm skies, the planets and the World Tree we built **stay**, but only as **hypoxia visions**. They appear when
blood oxygen and altitude illness (HACE) get bad. Real climbers report this, including a "third man" walking beside
them. Credible first, mythic later: the myth grows out of the physiology and nothing triggers it by script.
(Decision D3.)

---

## 3. What we reuse, what we build, what we freeze

### 3.1 Already built (reuse)
1:1 terrain and the 185 detail tiles of the route · camps and props · fixed ropes and clipping in · crevasse ladders
· seracs (part of the Icefall) · oxygen pickups · ice axe and first-person body · snow, footprints and trench ·
spindrift and drifts · weather and storms (Ultra Dynamic Sky) · body effects (heart rate, tunnel vision, frost,
shiver, faint, death zone) · altimeter HUD and compass · menus, settings and loading screens · sound system and
your recordings · data logger and charts · play-session monitor · route and summit robots · physiology model in
Python, already matching published data at 8,400 m.

### 3.2 To build (most already have specs)
| Area | Contents | Spec that exists |
|---|---|---|
| Body | The calibrated oxygen model in the game, acclimatisation from nights, fatigue, altitude illness (AMS, HAPE, HACE), cold hands (light version), medicine | `Physiology_Game_Integration_Spec.md`, `Systems_Backlog.md` BD1–BD7, BD9 |
| Time and season | Game clock, days, sleep, the season calendar, monsoon date per season, weather windows, forecasts with uncertainty, radio | BD3, new |
| Camps and loads | Camp stocks, carrying loads, pack weight, stove, sleeping in the tent, headlamp, camp HUD | `B4_Camps_Rest_Spec.md`, CP1–CP7 |
| Climbing | Ladder balance, rope ascending, slip and self-arrest | `B3_Climbing_Spec.md`, CL1–CL5, CL8 |
| Hazards | Icefall finished and walkable, snow bridges, serac zones, headlamp lines | HZ1–HZ3, HZ6 |
| Expedition | Modes, failure, debrief, leg skip, records | new (small) |
| First hour | Ladder training at Base Camp (real expeditions do this), first rotation as the tutorial, one line of help when it is needed | new |
| Sound | Music cues, mix, place sounds; you pick by ear | `B5_Sound_Plan.md`, AU1–AU4 |
| Steam | Steamworks SDK (achievements, cloud saves), Playtest app, builds through SteamPipe | new |
| Player data | Opt-in consent screen, anonymous upload of session summaries, privacy policy | new |
| Shipping | Packaged build, minimum-spec PC target, memory below 16 GB machines' limit, English + Simplified Chinese | new |
| Thesis | Virtual climber (fast simulation + strategy search), comparison with real expedition data | plan v2 B1, B2 |

### 3.3 Frozen (not in Early Access version 1)
The Sangye story and the 12 chapters · NPCs, MetaHumans, NPC following, Meshy characters · cinematic camera, tent
interior scenes · voice acting · the Dingboche village and the trek from Dingboche (a later free update could start
the game there) · descending by rappel, heat in the Western Cwm, the tent-holding storm, the avalanche cloud.
The code stays in the project, switched off. Nothing gets deleted.

---

## 4. Phases

### Phase 0 · Interim and release risks (Mon 7 Dec → Fri 18 Dec)
- **Me:** finish A2 (the calibrated oxygen model in the game, plus the sweep chart). Get as much of the Icefall leg
  (A4) as fits. Interim package A8: build, 3–5 min video, figures, report drafts.
- **Me (release risks, done early on purpose):** a full **packaged build**; memory and FPS on a minimum-spec profile;
  a **licence audit** of every asset (Fab, Megascans, Ultra Dynamic Sky and Weather, Mixamo, sounds, CC-BY scans,
  anything made with AI).
- **You:** Steamworks account and fee; ask the supervisor three things (what is due on 17/18 Dec, whether collecting
  player data is allowed and what ethics approval it needs, and the AI-use rules); present the interim.
- **Done when:** the interim is delivered; a packaged build runs from a clean start; the memory numbers and the
  licence list are known.

### Phase 1 · The expedition loop (Sat 19 Dec → Sun 31 Jan, 6 weeks)
- **Me:** body (calibrated SpO₂, acclimatisation, fatigue, illness), clock and season, forecasts and radio, camp
  stocks and loads, stove, sleep, headlamp and night, modes, failure, debrief, leg skip. An expedition robot that
  plays whole seasons. I turn off the story and NPC paths in the build.
- **You:** play the newest build every morning; choose the **name**; write the store page text; make or commission
  the capsule art; capture trailer v1 with me; open social accounts and post 3× a week; send the store page by
  22 Jan.
- **Done when:** one expedition plays Base Camp → summit → back with acclimatisation, weather and a debrief. The
  robot finishes 10 seasons without getting stuck. You have played one whole expedition.

### Phase 2 · Climbing, the Icefall, sound, Steam (Mon 1 Feb → Sun 28 Feb, 4 weeks)
- **Me:** ladders, rope ascending, slip and arrest; the Icefall finished and every leg walkable; the first hour
  (ladder training, tutorial rotation); music and mix; Steam SDK and the Playtest app; consent and data upload.
- **You:** store page live (about 1 Feb); pick the sounds by ear; place and polish visuals in the editor on the legs I
  give you; start the thesis chapters (introduction, related work: Steep, PEAK, Cairn, Jusant, Death Stranding).
- **Done when:** feature complete. A new player gets through the first hour without help, and the build is uploaded
  as the Playtest.

### Phase 3 · Playtest (Mon 1 Mar → Sun 4 Apr, 5 weeks)
- **Me:** daily fixes from Playtest reports and crash logs; performance on many PCs; Chinese translation; virtual
  climber and the comparison with real data (thesis RQ2); study analysis scripts (RQ3).
- **You:** run the Playtest community (a Discord server, answering reports); the title demonstration; the thesis
  method chapter; visual polish passes; content lock on Sun 28 Mar.
- **Done when:** no known crash; the minimum-spec target is met; the Playtest has given study data; the release
  build is with Valve on 1 Apr.

### Phase 4 · Launch (Mon 5 Apr → Thu 15 Apr)
- **Me:** release candidate, last fixes, day-one patch ready.
- **You:** launch trailer, keys to streamers and press, posts, press "Release".
- **Done when:** the game is on sale in Early Access.

### Phase 5 · Data and defense (Fri 16 Apr → end of May)
- **Me:** patches, data analysis, figures, drafts of the results chapter.
- **You:** pre-defense, writing the thesis, the defense.

---

## 5. Thesis inside the release

| Question | Answered by | Data |
|---|---|---|
| RQ1: does the model reproduce known high-altitude patterns? | The calibrated model + sweep | SpO₂ and heart rate by altitude against published values (started: matches Grocott 2009 at 8,400 m) |
| RQ2: does a virtual climber reproduce real Everest statistics? | **The AI approach**: a fast simulation of the same equations, plus a strategy search (evolutionary) | Success and death rates, with and without bottled oxygen, against published expedition data |
| RQ3: does the body feedback change player decisions? | Playtest and Early Access players, **opt-in** | Rests, turnarounds, oxygen use, deaths and debriefs; plus A/B variants from `Design_Study_Steep_PEAK.md` §10 (E1 one bar vs separate numbers, E4 debrief vs plain death screen), randomly assigned per player |

The Playtest is free, so it will bring more players, and more data, than Early Access sales. The Early Access
release adds data from April. Data collection needs **your supervisor's and the university's approval first**
(Phase 0).

---

## 6. Roles and the daily rhythm

**Each day**
1. **Morning:** you play the newest build for 30–60 minutes and report by voice, in a few words, with screenshots.
2. **Day:** I build systems and fix what you reported. You work your own track (below).
3. **Evening:** I make a build for the next morning and write 3–5 lines about what changed.
4. **Sunday:** milestone check against this plan, backup, a commit, and a push to GitHub (code and docs).

**Your track (about 10 h)**
| Part | Hours a day | What |
|---|---|---|
| Play and report | 1 | the morning build |
| Store, marketing, community | 2–3 | name, store page, art, trailer, posts (X, Reddit, Bilibili, Douyin or TikTok, YouTube Shorts), Discord |
| Editor work | 2–3 | visual placement and polish on legs I hand you; trailer and screenshot capture |
| Sound | ~0.5 | picks by ear |
| Thesis text | 2 | from February; your words, following the university's AI rules |
| Steam and admin | as needed | Steamworks, review submissions, pricing, the Early Access Q&A |

The marketing part matters more than it seems. A small Early Access game lives or dies by wishlists before launch.
A real 1:1 Everest with real physiology is a strong hook for short videos. Start posting in January.

**My track:** all code, systems, tools, builds, robots, data, figures and fixes, plus drafts of the technical text.

---

## 7. Capacity check (honest)

| Phase | My work (working days) | Calendar | My capacity* |
|---|---|---|---|
| 0 Interim + risks | 8.5 | 12 days | 9 |
| 1 Expedition loop | 26.5 | 44 days | 33 |
| 2 Climbing, Icefall, sound, Steam | 23 | 28 days | 21 |
| 3 Playtest + thesis AI | 28.5 | 35 days | 26 |
| 4 Launch | 6 | 11 days | 8 |
| **Total** | **92.5** | | **97** |

\*Assuming about 0.75 of a full working day per calendar day, because of my usage limits.

It fits only if you take the parts in section 6, and only with no new features. **If we fall behind, cut in this
order:** (1) cold hands, (2) self-arrest (ladders and ropes stay), (3) the music system shrinks to 3 fixed cues,
(4) Chinese moves to the first update, (5) the leg skip, (6) Purist mode. **Never cut:** the expedition loop, the
debrief, the player-data consent, performance, or the first hour.

---

## 8. Steam checklist

| Item | When | Notes |
|---|---|---|
| Steamworks account, $100 Steam Direct fee | this week | The fee can be recouped once the game earns $1,000; the 30-day wait for a first game starts at payment |
| Name, short and long description, tags, system requirements | Jan | the name is your decision (D2) |
| Capsule images (header, small, main, vertical, library), 5+ screenshots, trailer | Jan | your eye; I capture the shots |
| Content survey and **AI-content disclosure** | Jan | disclose honestly; read the current form |
| Privacy policy | Feb | needed because of the opt-in data upload |
| Coming Soon page live | ~1 Feb | at least 2 weeks before release |
| Playtest app and sign-up on the store page | 1 Mar | free; limited or open sign-up |
| Early Access Q&A (why EA, how long, what is planned, price plans) | Mar | |
| Price and regional prices | Mar | your decision (D6) |
| Release build through SteamPipe, sent for review | 1 Apr | Valve reviews the build and the store page |
| Release | 15 Apr | |

---

## 9. Risks

| Risk | What we do |
|---|---|
| **Ordinary PCs can't run it** (today it uses 10–12 GB of RAM; developed on an RTX 5070 Ti laptop) | Packaged build and memory measurement in Phase 0. Target: playable on a 16 GB / 8 GB-GPU PC. Lower settings and streaming work in Phases 2–3. |
| **Scope creep** (my old failure) | Feature lock on 1 Mar, content lock on 28 Mar. New ideas go to "after release", even good ones. |
| **An asset can't be sold** | Licence audit in Phase 0; replace anything doubtful early. |
| **Few players, so little data** | Free Playtest, marketing from January, wishlists from February. |
| **Data rules** (consent, ethics, privacy laws) | Opt-in only, anonymous, summaries only; supervisor and ethics approval in Phase 0. |
| **The laptop dies** | Your backups (A0) plus the weekly push. |
| **Valve rejects a review** | Store page sent 10 days early; build sent 2 weeks early. |
| **My usage runs out in a week** | Your track keeps moving without me; I put the most important items first in each week. |

---

## 10. Working rules (kept from v2, plus new ones)

- **Systems, not scenes.** If something needs hand-tuning per scene, acted NPCs, cutscenes or voice work, it is out.
- **One build a day.** You always play something new.
- **Fix regressions first.** A bug I caused comes before new work.
- **Looks and feel are your call.** I measure; you decide.
- **Performance first.** Measure before and after heavy changes.
- **Downloads** only with your OK, into `Downloads\`, never C:.
- **Git:** commit on local `main`; code and docs go to GitHub through the worktree. Never push `main`.

---

## 11. Decisions for you

| # | Decision | My proposal |
|---|---|---|
| D1 | The game in section 2: a solo expedition from Base Camp to the summit, systems only | **Yes** |
| D2 | The name on Steam: *Chomolungma*, *Yggdrasil's Peak*, or something new | *Chomolungma* (clear, real, searchable; I check Steam for clashes) |
| D3 | The myth only as hypoxia visions (realms, planets, World Tree, the "third man") | **Yes**: keeps the identity at no cutscene cost |
| D4 | Start at Base Camp, with the Dingboche trek as a later update | **Yes** |
| D5 | Default mode Expedition (one life per expedition); Guided and Purist as options | **Yes** |
| D6 | Early Access price | Decide in March. Similar games sell for $15–20. |
| D7 | Languages at launch: English + Simplified Chinese | **Yes**, if you check the Chinese text |
| D8 | Player data: opt-in, anonymous session summaries, uploaded | **Yes**, once your supervisor approves |
| D9 | Release date: Thu 15 Apr (buffer: Thu 29 Apr) | **15 Apr** |

---

Sources for the Steam rules: [Steam Direct](https://partner.steamgames.com/steamdirect) ·
[App fee](https://partner.steamgames.com/doc/gettingstarted/appfee) ·
[Early Access](https://partner.steamgames.com/doc/store/earlyaccess) ·
[Playtest](https://partner.steamgames.com/doc/features/playtest) ·
[Next Fest June 2027](https://partner.steamgames.com/doc/marketing/upcoming_events/nextfest/june_2027)
