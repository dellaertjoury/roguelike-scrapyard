# v6 enemies per lap 1-15 (openers, spawn interval, group size, cap, first spawn after GO, type mix, alive avg/peak)
# plus gunner fire rate / hit rate (parked vs moving) and damage received per minute by lap.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()

LAP = r"""
({ lap, car, mode }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause';
  G.wave = lap - 1; m.nextWave(); G.state = 'pause';
  const r = { lap, car, mode, openersQueued: 0, groups: [], spawnTimes: [], types: {}, alive: [], peak: 0, elite: null, shots: 0, shotsPerGunnerSec: 0, gunnerSec: 0, hits: 0, dmg: {}, dmgTotal: 0, lapSec: 0, firstSpawn: null, firstQueue: null, pendPeak: 0, cap: Math.min(72, 2 + lap * 4) };
  r._st = new Map(); r.pump = isFinite(G.pumpT); let goT = null, lastPend = new Set(), seen = new Set(), ebSeen = new Set(), f = 0;
  while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 300) {
    const hpB = G.P.hp, ebB = G.ebul.slice(), P = G.P;
    BOT.run(1, mode);
    if (goT == null && G.startT <= 0) { goT = G.time; r.openersQueued = G.pend.length }
    // new pending spawns this frame
    const fresh = G.pend.filter(s => !lastPend.has(s)); if (fresh.length && goT != null) { const t = +(G.time - goT).toFixed(2); if (r.firstQueue == null) r.firstQueue = t; r.groups.push([t, fresh.length, fresh.map(s => s.type[0]).join('')]) }
    lastPend = new Set(G.pend); r.pendPeak = Math.max(r.pendPeak, G.pend.length);
    r._hm = Math.max(r._hm || 0, G.enemies.filter(e => e.hose).length); for (const e of G.enemies) if (!seen.has(e)) { seen.add(e); r._spd = r._spd || {}; if (!e.elite) r._spd[e.type] = e.spd; r.types[e.type] = (r.types[e.type] || 0) + 1; if (e.elite) r.elite = e.type; if (r.firstSpawn == null) r.firstSpawn = +(G.time - goT).toFixed(2) }
    for (const b of G.ebul) if (!ebSeen.has(b)) { ebSeen.add(b); r.shots++ }
    if (G.state === 'pause' || G.state === 'play') { r.alive.push(G.enemies.length); r.peak = Math.max(r.peak, G.enemies.length); r.gunnerSec += G.enemies.filter(e => e.type === 'spit').length / 30; r.liveSec = (r.liveSec || 0) + (G.startT <= 0 ? 1 / 30 : 0); for (const e of G.enemies) if (e.type === 'thief') r._st.set(e, (e.stolen || 0) + (e.siph || 0)) }
    if (G.P.hp < hpB - 1e-6) { const d = hpB - G.P.hp; let src = 'other';
      if (ebB.some(b => !G.ebul.includes(b) && b.life <= 0 && Math.hypot(b.x - P.x, b.y - P.y) < P.r + 24)) { src = 'bullet'; r.hits++ }
      else { const e = G.enemies.find(e => Math.hypot(e.x - P.x, e.y - P.y) < P.r + e.r + 10); src = e ? 'ram:' + e.type : (G.crane.hit && G.crane.hit.has(P) ? 'crane' : 'other') }
      r.dmg[src] = (r.dmg[src] || 0) + d; r.dmgTotal += d }
    if (G.state === 'play' || G.state === 'pause') G.P.hp = G.S.maxhp; // invulnerable: measure only
  }
  r.lapSec = +(G.time - goT - 2.8).toFixed(1);
  const n = r.alive.length; r.aliveAvg = +(r.alive.reduce((a, b) => a + b, 0) / Math.max(1, n)).toFixed(1); delete r.alive;
  r.stolenL = +[...r._st.values()].reduce((a, b) => a + b, 0).toFixed(1); delete r._st; r.liveSec = +(r.liveSec || 0).toFixed(1); r.spawned = seen.size; r.wrecks = G.wrecks; r.shotsPerGunnerMin = +(r.shots / Math.max(1e-6, r.gunnerSec) * 60).toFixed(1);
  r.hitRate = +(r.hits / Math.max(1, r.shots)).toFixed(3); r.dmgPerMin = +(r.dmgTotal / Math.max(1, r.lapSec) * 60).toFixed(1);
  for (const k in r.dmg) r.dmg[k] = Math.round(r.dmg[k]);
  const gaps = []; for (let i = 1; i < r.groups.length; i++) gaps.push(r.groups[i][0] - r.groups[i - 1][0]);
  r.meanGap = gaps.length ? +(gaps.reduce((a, b) => a + b, 0) / gaps.length).toFixed(2) : null;
  r.meanGroup = r.groups.length ? +(r.groups.reduce((a, g) => a + g[1], 0) / r.groups.length).toFixed(2) : 0;
  r.groupHist = r.groups.reduce((h, g) => (h[g[1]] = (h[g[1]] || 0) + 1, h), {}); r.groups = r.groups.slice(0, 4);
  r.spdExpect = Object.fromEntries(['rust', 'spit', 'thief'].map(t => [t, +(G.S.top * (({ rust: .46, spit: .41, thief: .49 })[t] + Math.min(.05, lap * .004))).toFixed(1)])); r.spdSeen = Object.fromEntries(Object.entries(r._spd).map(([k, v]) => [k, +v.toFixed(1)])); r.top = G.S.top; delete r._spd; r.groupExpect = 1 + Math.floor((lap - 1) / 3) + (lap >= 4 ? .35 : 0); r.stolenG = +(G.stolen || 0).toFixed(2); r.hoseMax = r._hm; delete r._hm;
  return r;
}
"""

# controlled gunner test: one spitter at ~300 u, the player parked / circling / kiting, 60 s each
GUN = r"""
({ mode, lap }) => {
  const m = M, G = m.G; m.start(1); G.state = 'pause'; G.wave = lap - 1; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.spawnT = 1e9; G.pumpT = 1e9;
  G.obs = G.obs.filter(o => o.k === 'tower'); G.ramps = []; G.oil = []; G.cones = []; G.crane.t = 1e9;
  G.P.x = mode === 'parked' ? 1000 : 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; G.build = { }; m.recompute(); // no gun: the gunner stays alive
  G.pend.push({ x: 1300, y: 680, t: 0, max: 1, type: 'spit' }); step(1, 1/30, []);
  const e = G.enemies[0]; e.hp = e.max = 1e9;
  let cdShots = 0, cdPrev = 9, shots = 0, hits = 0, dmg = 0, seen = new Set(), times = [], ang = 0, dist = [];
  for (let i = 0; i < 30 * 60; i++) {
    G.fuel = 30; const P = G.P, hpB = P.hp;
    let keys = [];
    if (mode === 'circle') { keys = ['KeyW', P.sp > 150 ? 'KeyD' : 'KeyW'] }
    else if (mode === 'kite') { keys = BOT.plan('kite') }
    const eb = G.ebul.slice();
    step(1, 1/30, keys);
    if (mode !== 'chase') { e.x = 1300; e.y = 680; e.vx = e.vy = 0 } // a parked gunner (turret), so only shots count
    for (const b of G.ebul) if (!seen.has(b)) { seen.add(b); shots++; times.push(G.time) }
    const gone = eb.filter(b => !G.ebul.includes(b) && b.life <= 0 && Math.hypot(b.x - P.x, b.y - P.y) < P.r + 24).length; // removed by hitting the player
    if (e.cd > cdPrev + .5) cdShots++; cdPrev = e.cd;
    if (gone) { hits += gone } if (P.hp < hpB && Math.hypot(e.x - P.x, e.y - P.y) > P.r + e.r + 6) dmg += hpB - P.hp
    P.hp = G.S.maxhp; P.inv = 0; dist.push(Math.hypot(e.x - P.x, e.y - P.y));
  }
  const gaps = times.slice(1).map((t, i) => +(t - times[i]).toFixed(2));
  return { mode, lap, shotsPerMin: cdShots, bulletsSeen: shots, hits, hitRate: +(hits / Math.max(1, cdShots)).toFixed(2), dmgPerMin: Math.round(dmg), dmgPerShot: +(dmg / Math.max(1, hits)).toFixed(1),
    gapMin: Math.min(...gaps), gapMax: Math.max(...gaps), gapMean: +(gaps.reduce((a, b) => a + b, 0) / gaps.length).toFixed(2), meanDist: Math.round(dist.reduce((a, b) => a + b, 0) / dist.length), inRangeShare: +(dist.filter(d => d < 600).length / dist.length).toFixed(2) };
}
"""

async def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6enemies')
        await g.ev(BOTJS)
        await g.start(0)
        out = {'laps': [], 'gun': []}
        for lap in range(1, 16):
            for k in range(trials):
                r = await g.ev(LAP, {'lap': lap, 'car': k % 3, 'mode': 'kite'})
                out['laps'].append(r)
                print(json.dumps(r))
        for lap in [1, 3, 5, 10, 15]:
            for mode in ['parked', 'circle', 'kite', 'chase']:
                r = await g.ev(GUN, {'mode': mode, 'lap': lap}); out['gun'].append(r); print('GUN', json.dumps(r))
        out['errs'] = g.errs
        json.dump(out, open('results_v6_enemies.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
