# Ottokeirkhof

A low-poly drift-and-wreck survival roguelike that runs in the browser. The game is in West-Vlaams only.

Pick a junker, survive laps of derby cars until your tank runs dry, and spend the scrap you collect in the garage between laps.
Drifting heats your weapons (up to +80% fire rate), ramming at speed wrecks cars, and every fifth lap brings an elite.

## How a run works

- **Fuel is the lap clock.** A 30 L tank burns 1 L/s (2 L/s on nitro), so a lap lasts 30 s unless you refuel. The Reservetank part adds 10 L per level.
- **Gas pump** (from lap 6). A pump opens on a free pad in about 45% of laps (the Nafteradar roof part raises the chance; it's only offered once the pump exists). Stand on the pad and it pours its 30 L in at 6 L/s. Ramming it hard (≥ 140 u/s) dents it; three hard hits blow it up.
- **Pit start.** Every lap starts in the garage below the arena. During the 3-2-1 countdown the car drives up the driveway, the gate shuts behind it, and you take over mid-slide at GO. Nothing spawns before GO.
- **End of a lap.** When the tank is empty the lap ends: scrap within reach of your magnet is collected, you repair 20% of your hull, and the garage opens.
- **Garage.** Eight slots (two gun mounts, roof, hood, front and rear bumper, boot, sides). Each slot holds one part that you can level up or swap. Five cards are for sale each visit; higher-tier cards (Lv 2/3 straight away) get more common in later laps. Lock a card to keep it for the next visit, reroll the rest for scrap, or repair 50% of your hull.
- **Saved runs.** The run is saved in the browser after every garage visit and every purchase. Leaving mid-lap (main menu, closing the tab) saves it as a retry of that lap with the lap's scrap forfeited. The main menu offers to continue or abort the saved run. A wrecked run is deleted.

## What's on the field

The run builds up slowly. Each new thing joins on its own lap and gets a "Nieuw:" line in the message history:

| Lap | Joins |
|---|---|
| 1 | Rammers only: they line up and charge |
| 2 | Shooters: roof turret, keep their distance and lead their shots |
| 5 | Fuel thieves: hook a hose onto you and drain up to 6 L each (9 L per lap at most); wreck them to get a jerrycan with your fuel back |
| 6 | Gas pump: always opens on lap 6, after that in about 45% of laps |
| 10 | The first elite (then another one every 5 laps) |
| 11 | Wrecking ball: a crane in the top-left corner sweeps a ball across the arena every 22–34 s, after a 3 s GEVAAR sign |

On the lap a new enemy type joins, the first car out at GO is one of them. The laps are set in `UNLOCK` in `src/game.js`.

- **Elites.** From lap 10, one every five laps (10, 15, 20, …), each with a special move: the Harvester (chained saw blades), Big Wheel (leaps and slams) and the Wrecker (tow hook that reels you in; nitro breaks free).
- **Scenery.** Tyre piles (springy), hay bales, pallet piles and a radio tower (crashing into those costs hull), ramps (land on a car to crush it), traffic cones, oil slicks.

## Controls

| Key | Action |
|---|---|
| W A S D / arrows | Drive |
| Space | Handbrake. Hold it through a turn to drift |
| Shift | Nitro. It never refills on its own: only real drifts trickle a little back |
| P / Esc | Pause |

On touch screens on-screen buttons appear.

## On screen

- **Karkasse**: hull. **Ette**: weapon heat, which builds while you drift and raises your fire rate.
- **Schroot**: scrap and wrecks this run.
- **Dashboard** (bottom left): speed, nitro, fuel and lap number.
- **Signs** fall in at the top: a blue plate for each lap, green when the tank is empty, grey when you stop a lap, and a red GEVAAR plate with a white board for the wrecking ball.
- **Wa der gebeurde** (bottom right): history of messages, so you can read what you missed.

## Run it locally

It is plain HTML and ES modules with no build step. Browsers block modules opened from `file://`, so serve the folder:

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

three.js loads from the jsDelivr CDN through the import map in `index.html`.

## Publish on GitHub Pages

1. Push this folder to the `main` branch of the repo.
2. On GitHub go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to *Deploy from a branch*, pick `main` and `/ (root)`, then **Save**.
4. After a minute the game is live at `https://<your-user>.github.io/roguelike-scrapyard/`.

`.nojekyll` is included so GitHub serves the files as they are.

## How the code is organised

```
index.html        page shell: import map, all CSS, HUD and overlay markup
src/main.js       entry point: loading, input, saving when you leave mid-lap, the frame loop
src/game.js       simulation: all state (G), driving, enemies, weapons, laps, garage, saves
src/scene.js      three.js renderer: builds the arena and cars, draws G every frame, garage turntable
src/ui.js         DOM: menus, garage, settings, game over, HUD, signs, message history, floating texts
src/data.js       numbers to tune: cars, parts and slots, weapon stats, enemies and elites
src/i18n.js       every player-facing text (West-Vlaams)
src/assets.js     optional art loader
assets/           art (every file optional, see ART_PROMPTS.md); assets/signs/ holds the sign plates
playtest/         headless test harness (Playwright) and test reports
```

**Data flow.** `main.js` calls `update(dt)` in `game.js` in fixed steps of at most 1/30 s, then `render(dt)` in `scene.js` and `hud()` / `texts()` in `ui.js`. Only `game.js` changes the game state (`G`); the renderer and the UI read it. The UI calls game actions (`buy`, `reroll`, `nextWave`, `quitLap`, …) for the player's choices.

**Coordinates.** The simulation is 2D: an arena of 2000 × 1360 units (10 u ≈ 1 m), x to the right and y down. `scene.js` maps sim (x, y) to world (x, z), with y up. Speeds are in units per second; the speedometer shows them × 0.6 as km/h.

**Signs.** Each sign plate PNG is cut into a left and right half. Each half is a 9-slice CSS `border-image`, so a plate stretches to any text width with crisp corners (see the `signs` section at the end of the CSS in `index.html`).

Every function has a short comment above it that says what it does.

## Tuning

- Car speed, grip and handling: `CARS` in `src/data.js`.
- Part effects and prices: `PARTS` in `src/data.js`; weapon numbers per level in `WSTAT`.
- Enemy health, speed and damage per lap: `ENEMY` in `src/data.js`.
- When each enemy type, the pump and the crane join: `UNLOCK` in `src/game.js`.
- Lap flow, fuel, pump, thieves and the crane: the constants near the top of each section in `src/game.js`.

## Testing

`playtest/harness.py` opens the game in headless Chrome (Playwright) and exposes the game modules as `window.M`, plus a `step(n)` helper that advances the simulation by hand. The `REPORT_v*.md` files are the results of earlier test runs.
