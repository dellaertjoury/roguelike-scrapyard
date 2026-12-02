# v6 collisions part 2: pump blast into walls/piles, pump fallback spot, crane-lane objects, crane hit numbers,
# cars inside obstacles / outside the arena / stuck during real laps (bot, laps 1-10), GO wedge clear.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
SETUP = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v6_collide.py')).read().split('SETUP = r"""')[1].split('"""')[0]

WALLBLAST = r"""
() => {
  // pump right by the wall; enemies between pump, wall and piles; the player sets it off by ramming it from the left
  const G = ARENA(0, 5); const P = G.P; G.pump = { x: 1880, y: 680, res: 30, got: 0, empty: false, hp: .0001, id: 1 }; G.obs = [{ x: 1930, y: 590, r: 30, k: 'tire', v: 0 }, { x: 1890, y: 790, r: 36, k: 'pallet', v: 0 }];
  G.pend = [{ x: 1940, y: 680, t: 0, max: 1, type: 'rust' }, { x: 1915, y: 630, t: 0, max: 1, type: 'spit' }, { x: 1930, y: 740, t: 0, max: 1, type: 'thief' }]; step(1, 1/30, []);
  for (const e of G.enemies) { e.hp = e.max = 1e6; e.cd = 1e9; e.spd = 0 }
  P.x = 1780; P.y = 680; P.a = 0; P.vx = 320; P.vy = 0;
  let inside = 0, outside = 0, k = 0, broke = null, nan = false, maxPen = 0;
  while (k++ < 60) { if (!G.pump.broken) { P.vx = 320; P.vy = 0 } else if (broke == null) broke = k; step(1, 1/30, []);
    for (const o of [P, ...G.enemies]) { if (!isFinite(o.x)) nan = true; if (o.x > M.AW - M.EDGE - o.r + .5 || o.y < M.EDGE + o.r - .5 || o.y > M.AH - M.EDGE - o.r + .5) outside++; for (const b of G.obs) { const pen = b.r + o.r - Math.hypot(b.x - o.x, b.y - o.y); if (pen > 1) { inside++; maxPen = Math.max(maxPen, pen) } } } }
  return [{ label: 'player rams pump by the wall', broke, framesInsideObs: inside, maxPen: +maxPen.toFixed(1), framesPastWall: outside, nan, hp: +P.hp.toFixed(1) }];
}
"""

CRANEHIT = r"""
() => {
  const out = [];
  for (const car of [0, 1, 2]) {
    const G = ARENA(car, 3); const P = G.P; G.crane = { st: 'swing', t: 0, side: 0, from: 0, to: 1, a: M.CRANE.ends[0], R: 900, hit: new Set() };
    // stand on the arc at mid swing
    const a = (M.CRANE.ends[0] + M.CRANE.ends[1]) / 2; P.x = M.CRANE.x + Math.cos(a) * 900; P.y = M.CRANE.y + Math.sin(a) * 900; P.vx = P.vy = 0; const hp0 = P.hp;
    let v = 0, hitAt = null, slide = 0;
    for (let i = 0; i < 90; i++) { step(1, 1/30, []); if (hitAt == null && P.hp < hp0) { hitAt = i; v = Math.hypot(P.vx, P.vy); slide = P.slideT } }
    out.push({ car: G.car.id, dmg: +(hp0 - P.hp).toFixed(1), armor: Math.min(.7, G.S.armor), kickSpeed: Math.round(v), slideT: +slide.toFixed(2), end: [Math.round(P.x), Math.round(P.y)] });
  }
  return out;
}
"""

PUMPSPOT = r"""
(n) => {
  // pumps open on layout pads; with fewer pads the fallback random spot is used: does it land on oil / crane lane / GO wedge?
  const m = M, G = m.G; m.start(0); G.state = 'pause';
  const crane = (x, y, mm) => Math.abs(Math.hypot(x - m.CRANE.x, y - m.CRANE.y) - 900) < 85 + mm;
  const c = { tries: 0, fallback: 0, onOil: 0, inCraneLane: 0, nearRampLane: 0, none: 0, pads: { 1: 0, 2: 0, 3: 0 } };
  for (let i = 0; i < n; i++) {
    m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; c.pads[G.pads.length] = (c.pads[G.pads.length] || 0) + 1;
    // put the player somewhere random and ask for a pump
    G.P.x = m.rnd(200, m.AW - 200); G.P.y = m.rnd(200, m.AH - 200); G.pump = null; G.pumpNext = null; G.pumpT = .001; step(1, 1/30, []); c.tries++;
    const pu = G.pump; if (!pu) { c.none++; continue }
    const onPad = G.pads.some(p => p.x === pu.x && p.y === pu.y); if (!onPad) c.fallback++;
    if (G.oil.some(o => Math.hypot(o.x - pu.x, o.y - pu.y) < o.r + m.PUMP_R)) c.onOil++;
    if (crane(pu.x, pu.y, m.PUMP_R * .5)) c.inCraneLane++;
    G.wave = 0;
  }
  return c;
}
"""

CRANEOBJ = r"""
(n) => { const m = M, G = m.G, k = {}; for (let i = 0; i < n; i++) { m.makeObs(); for (const o of G.obs) if (Math.abs(Math.hypot(o.x - m.CRANE.x, o.y - m.CRANE.y) - 900) < 85 + o.r) k[o.k] = (k[o.k] || 0) + 1 } return k }
"""

# real laps with the bot: anything inside obstacles, outside the arena, NaN, stuck cars, GO-wedge hits
LAPS = r"""
({ car, laps }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause';
  const c = { car, framesEnemyInObs: 0, framesPlayerInObs: 0, maxEnemyPen: 0, maxPlayerPen: 0, outside: 0, nan: 0, stuckEnemySec: 0, longestStuck: 0, enemies: 0, goHits: 0, goRuns: 0, pinReversals: 0, inRamp: 0, examples: [] };
  for (let L = 0; L < laps; L++) {
    // hold throttle for 1.5 s after GO: does it hit anything? (wedge kept clear)
    let goT = null, hitGO = false, f = 0; const stuck = new Map();
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) {
      const early = G.startT <= 0 && goT != null && G.time - goT < 1.5;
      if (G.startT > 0 || early) { G.keys = { KeyW: true }; if (G.state === 'pause') G.state = 'play'; m.update(1/30); if (G.state === 'play') G.state = 'pause'; if (G.startT <= 0 && goT == null) goT = G.time; if (early && (G.P.hitObs || -9) > goT) hitGO = true }
      else BOT.run(1, 'kite');
      G.P.hp = G.S.maxhp;
      for (const e of G.enemies) {
        if (!isFinite(e.x + e.y)) c.nan++;
        if (e.x < m.EDGE + e.r - 1 || e.x > m.AW - m.EDGE - e.r + 1 || e.y < m.EDGE + e.r - 1 || e.y > m.AH - m.EDGE - e.r + 1) { c.outside++; c.maxOut = Math.max(c.maxOut || 0, Math.max(m.EDGE + e.r - e.x, e.x - (m.AW - m.EDGE - e.r), m.EDGE + e.r - e.y, e.y - (m.AH - m.EDGE - e.r))) }
        for (const b of G.obs) { if ((e.z || 0) >= (b.h || 26)) continue; const pen = b.r + e.r - Math.hypot(b.x - e.x, b.y - e.y); if (pen > 2) { c.framesEnemyInObs++; c.maxEnemyPen = Math.max(c.maxEnemyPen, pen); if (c.examples.length < 6 && pen > 8) c.examples.push({ lap: G.wave, type: e.type, k: b.k, pen: +pen.toFixed(1) }) } }
        for (const r of G.ramps) { const dx = e.x - r.x, dy = e.y - r.y, u = dx * r.c + dy * r.s, v = -dx * r.s + dy * r.c; if (u > 0 && u < r.L && Math.abs(v) < r.W / 2 && r.H * u / r.L > (e.z || 0) + 9) c.inRamp++ }
        const sp = Math.hypot(e.vx, e.vy), dP = Math.hypot(e.x - G.P.x, e.y - G.P.y);
        if (sp < 15 && dP > 120 && !e.elite) { const s = (stuck.get(e) || 0) + 1 / 30; stuck.set(e, s); c.stuckEnemySec += 1 / 30; c.longestStuck = Math.max(c.longestStuck, s) } else stuck.set(e, 0);
      }
      const P = G.P; if (!isFinite(P.x + P.y)) c.nan++; if (!P.intro && (P.x < m.EDGE + P.r - 1 || P.x > m.AW - m.EDGE - P.r + 1 || P.y < m.EDGE + P.r - 1 || P.y > m.AH - m.EDGE - P.r + 1)) { c.playerOutside = (c.playerOutside || 0) + 1; c.maxPlayerOut = Math.max(c.maxPlayerOut || 0, Math.max(m.EDGE + P.r - P.x, P.x - (m.AW - m.EDGE - P.r), m.EDGE + P.r - P.y, P.y - (m.AH - m.EDGE - P.r))) }
      for (const b of G.obs) { if (P.z >= (b.h || 26)) continue; const pen = b.r + P.r - Math.hypot(b.x - P.x, b.y - P.y); if (pen > 2) { c.framesPlayerInObs++; c.maxPlayerPen = Math.max(c.maxPlayerPen, pen) } }
    }
    c.goRuns++; if (hitGO) c.goHits++;
    if (G.state !== 'shop') break; m.nextWave(); G.state = 'pause';
  }
  c.maxEnemyPen = +c.maxEnemyPen.toFixed(1); c.maxPlayerPen = +c.maxPlayerPen.toFixed(1); c.stuckEnemySec = +c.stuckEnemySec.toFixed(1); c.longestStuck = +c.longestStuck.toFixed(1);
  return c;
}
"""

# GO wedge: many layouts, throttle (+/- steering) held from hand-over for 2 s: does anything get hit?
GOWEDGE = r"""
(n) => { const m = M, G = m.G; m.start(0); G.state = 'pause'; const res = { runs: 0, hits: 0, byKind: {}, byKeys: {} };
  for (let i = 0; i < n; i++) { const keys = [['KeyW'], ['KeyW', 'KeyA'], ['KeyW', 'KeyD'], ['KeyW', 'ShiftLeft']][i % 4];
    G.wave = 0; m.nextWave(); G.state = 'pause'; G.spawnT = 1e9; let goT = null, hit = null;
    for (let f = 0; f < 30 * 5.2; f++) { G.keys = {}; for (const k of keys) G.keys[k] = true; if (G.state === 'pause') G.state = 'play'; m.update(1/30);
      if (G.startT <= 0 && goT == null) goT = G.time; if (goT != null && G.time - goT > 2) break;
      if (goT != null && !hit) { const P = G.P; for (const b of G.obs) if (Math.hypot(b.x - P.x, b.y - P.y) < b.r + P.r + .5 && P.z < (b.h || 26)) { hit = b.k; break } if (!hit && G.ramps.some(r => { const dx = P.x - r.x, dy = P.y - r.y, u = dx * r.c + dy * r.s, v = -dx * r.s + dy * r.c; return u > 0 && u < r.L + 2 && Math.abs(v) < r.W / 2 + 2 && r.H * u / r.L > P.z + 7 })) hit = 'rampside'; if (!hit && G.oil.some(o => Math.hypot(o.x - P.x, o.y - P.y) < o.r * .9)) hit = 'oil' } }
    if (G.state === 'play') G.state = 'pause';
    res.runs++; if (hit) { res.hits++; res.byKind[hit] = (res.byKind[hit] || 0) + 1; res.byKeys[keys.join('+')] = (res.byKeys[keys.join('+')] || 0) + 1 } }
  return res }
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6collide2')
        await g.ev(BOTJS); await g.start(0); await g.ev(SETUP)
        out = {}
        out['wallBlast'] = await g.ev(WALLBLAST); print('WALLBLAST', json.dumps(out['wallBlast']), flush=True)
        out['crane'] = await g.ev(CRANEHIT); print('CRANE', json.dumps(out['crane']), flush=True)
        out['craneObj'] = await g.ev(CRANEOBJ, 2000); print('CRANEOBJ', json.dumps(out['craneObj']), flush=True)
        out['pumpSpot'] = await g.ev(PUMPSPOT, 600); print('PUMPSPOT', json.dumps(out['pumpSpot']), flush=True)
        out['goWedge'] = await g.ev(GOWEDGE, 400); print('GOWEDGE', json.dumps(out['goWedge']), flush=True)
        out['laps'] = []
        for car in [0, 1, 2]:
            for k in range(2):
                r = await g.ev(LAPS, {'car': car, 'laps': 15}); out['laps'].append(r); print('LAPS', json.dumps(r), flush=True)
        out['errs'] = g.errs
        json.dump(out, open('results_v6_collide2.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
