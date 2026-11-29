# Ottokeirkhof v5 playtest (commit 253e3de)

Pinned copy (`git archive 253e3de` → /home/claude/okh_v5). Nothing in src/ or index.html was edited.
Re-run: `playtest/v5_run.sh v5_<name>.py [args]` (port 8766). Scripts: v5_smoke, v5_save, v5_nostorage, v5_enemies,
v5_ram, v5_collide, v5_collide2, v5_pump, v5_econ, v5_perf, v5_spike, v5_elites, v5_misc, v5_ui.
Results: results_v5_*.json, logs v5_logs/, screenshots shots/v5_*.png.

## Headline
Stable: 0 console errors (except deliberately corrupted saves), no NaN, no tunnelling up to 1600 u/s, no leaks over
12 laps / 12 garage visits / 4 resumes. Saves round-trip with 0 differences across a real reload. Every v5 change
behaves as specified. Remaining issues are design/economy:
1. Pause → garage = free rerolls and endless farming at a fixed lap (H1).
2. Thieves still take 9–28 L per lap from lap 3; two can hook at the same moment (H2).
3. Pumps explode while you fill: enemies set off 18% of pumps (M2).
4. Lap 3 is as busy as lap 4 (M1).
5. Ramming is lopsided: hearse one-shots everything to lap 10, hatch pays 14–21% hull per ram (M3).

## Verification (changes since v4)
| Area | Measured | OK |
|---|---|---|
| Honest top speed | hatch 283.9 / muscle 254.0 u/s after 8 s (top 285 / 255) | ✔ |
| Enemy speed shares | .51/.46/.54 × top (+.004/lap, max +.05) | ✔ |
| Ram self-damage | per kill at top: hatch 10.3 HP (14.7%), muscle 7.5 (7.5%), hearse 4.2 (2.8%) | ✔ |
| Wedge after GO | 400 hand-overs, 0 hits | ✔ |
| quitLap | same lap, no heal, elite replays | ✔ (H1) |
| One theft per thief | yes, max 6 L; two thieves hooked on the same frame | partly |
| Ground scrap 2× magnet | bot loses 10–56 scrap/lap on the ground | ✔ |
| Crash damage | pallet 0/1/2, tower 1/3/5 exactly | ✔ |
| Gunner fire | 31–33 shots/min, gaps 1.53–2.20 s | ✔ |
| Crane | 45 dmg, kick 520, slideT .45 | ✔ |
| Pump | (v−50)·0.32 per hit, blast exactly 300, wreck 0 L | ✔ |
| Oil | yaw ≤149°/s; 144–174° with no input, 1–4° with counter-steer; enemies 110–129°/s; 0 bad placements in 2000 layouts | ✔ |
| Cones on ramps | z 29.3 on a 30 ramp, flew 340 u | ✔ |
| Layout | 0 ramps 38%, 1 54%, 2 8%; 0 overlaps | ✔ |
| Tier odds | match formula (lap 10: 49/24 vs 45/30) | ✔ |
| Garage 3D | 18–43 draw calls, 0.13–0.73 ms, 0 frames while hidden, no growth | ✔ |
| Saved runs | exact round trip | ✔ |

## Findings
### High
- **H1 Pause → garage = free rerolls + endless farming.** quitLap (game.js:330) → endWave(true) → openShop (game.js:470)
  re-rolls the shop and resets rerollCost; lap doesn't advance; scrap kept. 10 quits in countdown = 10 offers for 0
  scrap; farming lap 3 for 10 cycles = +218 scrap. Fix: keep offer/rerollCost on retry; forfeit lap scrap on quit or
  count it as a lap; block quit during countdown.
- **H2 Thieves still drain the tank.** Stolen L per lap: 3: 8.8, 5: 11.6, 6: 15.9, 7: 16.9, 8: 20.8, 9: 28.3, 10: 16.2.
  Laps 9–10 last 17–19 s, 11–12 11–15 s. Two thieves hooked at the same moment (cooldown only set on drop,
  game.js:369; 2 hoses allowed, game.js:1041). Fix: cooldown on hook, one hose at a time, cap ~8–10 L/lap.

### Medium
- **M1 Lap 3 too busy.** Alive avg/peak laps 1–5: 1.2/2.7, 2.3/4.3, 7.3/13.7, 8.6/15.7, 11.5/20.3. Group size
  1+floor(wave/3) + 35% extra from lap 3 (game.js:996); 39% spitters on lap 3. Fix: 1+floor((wave−1)/3), extra from lap 4.
- **M2 Pumps blow up while you fill.** Parked bot: 19/60 exploded (11 by enemies), ~18.6 HP per blast. Fix: enemies
  don't dent, threshold ~110 u/s, or post at the pad edge.
- **M3 Ramming lopsided; being rammed counts as your ram.** rel·0.25·ram·mass: hatch 0.64 vs hearse 3.58. Rust ramming
  a parked hearse takes 90–143 (game.js:1088–1100). Fix: ram·√mass, hatch ram bonus, pay out only when pv > ev.
- **M4 Phone garage (390×844) broken**: one card visible, stats plate over the car (v5_garage_390x844.png).
- **M5 Part descriptions cut to one line** at 1280×720 / 1366×768, no tooltip; slot chips truncated.
- **M6 Corrupted saves** (31 variants): offer as string/object → TypeError, Continue dead; hp "abc" → NaN hull, can't
  die; nitro "x" → NaN SVG; bad towerPos → NaN enemies; crane side 5 → NaN; rerollCost −5 → rerolling pays; scrap 1e12
  wraps; hp 0 → full; wave "5" stays string; menu shows "NaN schroot"/"Invalid Date". Fix: validate every field,
  try/catch → clearRun().

### Low
L1 pause hint says the run is lost (it's kept) · L2 abort confirm stays armed forever · L3 V8 also speeds up enemies ·
L4 pump-spot fallback lands on oil/crane lane; only 18% of layouts get 3 pads · L5 34/2000 cones inside obstacles, 39
on oil · L6 cars poke ≤13 u into walls, ≤17 u into piles · L7 lethal hit on the frame the tank empties is skipped ·
L8 gunners never lead (22–32% hit circling, 0% kiting) · L9 phone HUD hull number cut, lap banner over drift meter.

Design notes: closing mid-lap undoes that lap; closing during the 2.8 s fuel sign loses that lap; the bot never killed
an elite (18/18 survived).

## Enemies per lap (kiting bot, invulnerable, 3 runs)
| Lap | Openers | Spawn gap s | Group | Cap | Spawned | rust/spit/thief % | Alive avg | Peak | Lap s | Stolen L | Dmg/min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 3.28 | 1.0 | 6 | 13 | 100/0/0 | 1.2 | 2.7 | 45 | 0 | 74 |
| 2 | 1 | 2.76 | 1.0 | 10 | 12 | 81/0/19 | 2.3 | 4.3 | 34 | 0.5 | 24 |
| 3 | 1 | 2.67 | 2.18 | 14 | 26 | 51/39/10 | 7.3 | 13.7 | 32 | 2.9 | 95 |
| 4 | 2 | 2.24 | 2.27 | 18 | 38 | 56/31/13 | 8.6 | 15.7 | 37 | 10.2 | 120 |
| 5 | 3 | 1.94 | 2.25 | 22 | 29 | 57/30/10 | 11.5 | 20.3 | 28 | 4.2 | 234 |
| 6 | 3 | 2.07 | 3.06 | 26 | 54 | 53/34/13 | 16.6 | 25.7 | 35 | 11.6 | 116 |
| 7 | 3 | 1.86 | 2.86 | 30 | 36 | 56/27/17 | 18.7 | 30 | 24 | 9.7 | 125 |
| 8 | 4 | 1.62 | 3.04 | 34 | 53 | 52/38/10 | 23.3 | 34 | 27 | 14.6 | 340 |
| 9 | 4 | 0.69 | 3.37 | 38 | 58 | 48/37/15 | 23.9 | 38 | 19 | 14.2 | 355 |
| 10 | 5+elite | 0.77 | 3.75 | 42 | 48 | 48/34/15 | 27.4 | 42 | 17 | 12.6 | 437 |
| 11 | 5 | 0.69 | 3.45 | 46 | 55 | 50/31/19 | 23.1 | 45 | 11 | 18.8 | 622 |
| 12 | 5 | 0.68 | 3.52 | 50 | 78 | 50/31/19 | 29.2 | 50 | 15 | 24.1 | 656 |

Gunner: 31–33 shots/min; parked 100% hit (120/158/211 dmg/min at laps 1/5/10), circling 22–32%, kiting 0%.

## Ram damage (one ram at top speed)
| Car | Lap 1 | Lap 3 | Lap 5 | Lap 8 | Lap 10 | Self per ram |
|---|---|---|---|---|---|---|
| Hatch | kills | no | no | no | no | 13–21% hull |
| Muscle | kills | kills | mostly | no | no | 7–12% |
| Hearse | kills | kills | kills | kills | kills | 2.4–2.8% |
Plow doubles damage and halves self-damage; ballast second.

## Economy (god-mode kiting bot, laps 1–10)
| Lap | Lap s | Scrap | Lost on ground | Wrecks | Median price | Parts | Tier2/3 % | Stolen L |
|---|---|---|---|---|---|---|---|---|
| 1 | 31.7 | 10.9 | 10.3 | 6.7 | 16 | 0.6 | 0/0 | 0 |
| 3 | 41.4 | 83.4 | 27.7 | 24.0 | 24 | 2.9 | 11/0 | 8.8 |
| 5 | 35.3 | 109 | 40.0 | 27.9 | 42 | 2.6 | 16/4 | 11.6 |
| 8 | 32.2 | 291 | 44.7 | 68.8 | 79 | 2.7 | 51/18 | 20.8 |
| 10 | 23.9 | 191 | 55.7 | 45.6 | 120 | 1.9 | 49/24 | 16.2 |
Income/price 0.7 on lap 1, 1.6 lap 2, then 2–4 per lap: sane apart from H1. Pump laps earn 1.6–3.8× more.
Mortal bot reached: hatch 2/3/6, muscle 3/4/8, hearse 5/6/6.

## Performance (swiftshader)
Lap 11, every weapon: 24 cars 0.40 ms mean update / 249 draw calls; 48 cars 0.95 ms / 432; 72 cars 0.72 ms / 608;
48 + pump blast 0.73 ms / 469. Normal play 0.10–0.21 ms mean. Geometries flat, heap 32–51 MB no trend. ~8 draw calls
per car: instancing enemies would help mid-range laptops.
