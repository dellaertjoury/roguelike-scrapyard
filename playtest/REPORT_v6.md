# Ottokeirkhof v6 playtest (commit 366a960)

Pinned copy (`git archive 366a960` → /home/claude/okh_v6); nothing in src/ or index.html edited.
Re-run: `playtest/v6_run.sh v6_<name>.py` (port 8767). Results: results_v6_*.json, logs v6_logs/, shots shots/v6_*.png.

## Headline
Stable: no page errors, no NaN, no tunnelling to 1600 u/s, no leaks over 15 laps / 10 resume cycles. 12 of 14 changes
exactly as specified; thieves (capped thief clings) and the lethal-frame fix (only spawns/scenery) are partial.
The v5 quit-farm is gone (0 scrap over 12 cycles).

## Verification (v5 → v6 changes)
| # | Change | Result |
|---|---|---|
| 1 | quit keeps shop/reroll, forfeits lap scrap | ✔ (but see H1) |
| 2 | one hose, cooldown on hook, 9 L cap | ✔, max 9.0 L; M1 bug |
| 3 | only player dents pump, from 110 | ✔, 0 enemy dents in 120 laps |
| 4 | group sizes, 20% spitters lap 3 | ✔ (cliff moved to lap 4, H2) |
| 5 | save validation | ✔ 44 corrupt variants rejected |
| 6 | ram formula | ✔ within 3%; rammed while parked deals 0 |
| 7 | gunners lead | ✔ circling 39–63% hits, kiting 22–36% |
| 8 | settle() | ✔ max 3.6 u into a pile (v5 17 u) |
| 9 | no fuel rescue on death frame | partly (L1) |
| 10 | pads / fallback / cones / ramp barriers | ✔ 3 pads in 97.3% (v5 18%) |
| 11 | SPEED_K | ✔ .464/.422/.498 at lap 1 |
| 12 | message history, popups, bigger text | ✔ (M5, M6, L3) |
| 13 | phone garage, tooltips, 2-line clamp | partly (M3, M4) |
| 14 | sign padding, crane opacity .8–1 | ✔ |

## Findings
### High
- **H1 Pause → Main menu → Continue = free lap undo with full HP and nitro** (main.js:22–26, game.js:270–285): restores
  the garage save. Fix: save HP/nitro and retry=true when leaving mid-lap, or mark inLap and apply quitLap rules.
- **H2 Difficulty cliff now at lap 4** (game.js:1044–1045): alive avg 2.6 → 9.4, dmg/min 64 → 289; deaths cluster at
  laps 4–5. Fix: phase in one change per lap (fractional group size, extra from lap 6, 1 opener on lap 4).
### Medium
- **M1 A capped thief never lets go** (game.js:1085–1089): stays hooked at 0 L/s, red vignette stays on. Fix: drop the
  hose when G.stolen ≥ cap.
- **M2 Pump post in the pad centre gets rammed**: driving at the pump blew it up in 38/60 pump laps. Fix: post at the
  pad edge / non-solid, more HP, longer per-hit cooldown.
- **M3 Phone garage: stats bottom hidden under the 2-row footer** (padding 84 px vs 117 px footer).
- **M4 Slot-chip names break mid-word** at all desktop sizes (overflow-wrap:anywhere).
- **M5 Drift banks flood the history**: 12–14 of 17 lines in a lap are "Slieren N".
- **M6 History panel overlaps the drift meter** (1366/1280) and the lap/crane signs on phones.
### Low
L1 lethal bullet/ram/crane hit on the empty-tank frame still skipped (fuel check runs before enemies) · L2 a failed
resume leaves a stale continue panel · L3 banner logged after first-frame messages · L4 tow hook pulls you in the air ·
L5 crane never reaches 42% of the arena · L6 fire cooldowns reset not carried (cooler 3: 3.0 vs 3.24 shots/s) · L7
crowds overlap at lap 12+ (single push pass) · L8 retrieved stolen fuel still counts to the cap · L9 empty offer and
centre tower accepted in saves · L10 V8 also speeds up enemies · L11 pump laps earn 2–6× more.

## Enemies per lap (kiting bot)
| Lap | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|
| Alive avg | 1.6 | 1.7 | 2.6 | 9.4 | 12.5 | 15.6 | 24.9 | 31.6 | 38.7 | 49.2 |
| Dmg/min | 9 | 46 | 64 | 289 | 181 | 177 | 422 | 407 | 392 | 1129 |
| Stolen L | 0 | 1.8 | 3.6 | 5.3 | 3.4 | 4.6 | 6.2 | 4.3 | 5.2 | 9.0 |

## Ram (lap 1, top speed, no parts): dealt / self % hull
Hatch 79 / 13.2% (kills to lap 5) · Muscle 96 / 9.7% (lap 5) · Hearse 246 / 4.7% (lap 10+). Plow 3 roughly doubles.

## Economy (god-mode bot)
Income ÷ median price: lap 1 0.6, lap 2 1.1, lap 3 1.4, then 2–3.2. Laps 1–2 thin. Quit farm 0.

## Part effects
All 25 parts measured against their card text: all match, except cooler (+25–30% vs +36%, L6).

## Performance
72 cars: update 0.92 ms mean, 622 draw calls, 129k triangles (~9 calls per car; instancing would help laptops).
15 laps: no geometry/texture/heap growth. Garage preview: 0 frames while hidden.
