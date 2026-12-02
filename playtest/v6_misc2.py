# v6 misc part 2: main-menu route vs pause->garage (HP rollback), drift/air log spam with a drift-happy driver,
# spawn positions (5000 queued spawns), crane timing / hits over real laps, cones, airborne immunity, blur/pause.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
SETUP = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v6_parts.py')).read().split('SETUP = r"""')[1].split('"""')[0]

DRIFTSPAM = r"""
async ({ pattern }) => {
  // a driver who flicks the car sideways all lap long: how many history lines per minute, and what is left visible?
  const m = M, G = m.G, UI = await import('/src/ui.js'); ARENA(1, 3, []); G.fuel = 30; G.tank = 30; G.P.x = 1000; G.P.y = 680; G.P.vx = 240;
  const n0 = G.log.length, seen = new Set(G.log); let f = 0;
  const e = DUMMY('rust', 1100, 680);
  while (G.state !== 'clear' && f++ < 30 * 40) {
    const ph = f % (pattern === 'short' ? 66 : 150); const keys = ['KeyW'];
    if (pattern === 'short') { if (ph < 40) keys.push('KeyD', 'Space') } else { if (ph < 120) keys.push('KeyD', 'Space') }
    if (Math.hypot(G.P.x - 1000, G.P.y - 680) > 420) { G.P.x = 1000; G.P.y = 680 }
    HOLD([e], [[G.P.x + 150, G.P.y]]); e.hp = 1e6;
    step(1, 1/30, keys); UI.hud();
  }
  const lines = G.log.filter(r => !seen.has(r));
  const drift = lines.filter(r => /Slieren/.test(r.s)).length;
  return { pattern, lapSec: +(f / 30).toFixed(1), lines: lines.length, driftLines: drift, perMin: +(lines.length / (f / 30) * 60).toFixed(1), visible: [...document.querySelectorAll('#logList li')].map(l => l.textContent) };
}
"""

MENUROUTE = r"""
async () => {
  // take damage mid-lap, then (a) pause -> garage, (b) pause -> main menu -> continue. HP / nitro / wave / scrap after each.
  const m = M, G = m.G, UI = await import('/src/ui.js'), out = {};
  m.start(1); G.state = 'play'; let k = 0; G.startT = 0; G.P.intro = false; G.fuel = .001; while (G.state !== 'shop' && k++ < 200) m.update(1/30);
  G.scrap = 300; G.P.hp = G.S.maxhp; G.P.nitro = 1; m.saveRun(); const w = G.wave;
  // (a)
  m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.P.hp = 20; G.P.nitro = .05; G.scrap += 40; G.state = 'pause'; m.quitLap(); k = 0; while (G.state !== 'shop' && k++ < 200) m.update(1/30);
  out.pauseGarage = { wave: G.wave, hp: Math.round(G.P.hp), nitro: +G.P.nitro.toFixed(2), scrap: G.scrap, title: (document.getElementById('shopTitle') || {}).textContent };
  // (b) the same from a fresh garage save
  m.start(1); G.state = 'play'; k = 0; G.startT = 0; G.P.intro = false; G.fuel = .001; while (G.state !== 'shop' && k++ < 200) m.update(1/30);
  G.scrap = 300; G.P.hp = G.S.maxhp; G.P.nitro = 1; m.saveRun();
  m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.P.hp = 20; G.P.nitro = .05; G.scrap += 40;
  const raw = localStorage.getItem('ottokeirkhof-run'); G.state = 'menu'; G.P = null; m.makeObs(); UI.buildMenu(); UI.show('menu'); const ok = m.resumeRun(); if (!ok) return { resumeFailed: true, raw, loaded: m.loadRun() };
  out.menuContinue = { wave: G.wave, hp: Math.round(G.P.hp), nitro: +G.P.nitro.toFixed(2), scrap: G.scrap, nextLap: (() => { m.nextWave(); G.state = 'pause'; return G.wave })() };
  return out;
}
"""

SPAWNS = r"""
(n) => {
  // force the spawn queue n times at random player spots on real layouts; where do markers land?
  const m = M, G = m.G; m.start(1); G.state = 'pause'; G.wave = 5; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.crane.t = 1e9; G.pumpT = 1e9;
  const c = { samples: 0, failed: 0, tooClose: 0, minD: 1e9, inObs: 0, onRampBody: 0, onRampLane: 0, onOil: 0, onPad: 0, inCraneLane: 0, outside: 0, offScreen: 0, nearWallBand: 0, dist: [0, 0, 0, 0] };
  const crane = (x, y) => Math.abs(Math.hypot(x - m.CRANE.x, y - m.CRANE.y) - 900) < 85;
  let tries = 0;
  while (c.samples < n && tries++ < n * 3) {
    if (tries % 200 === 0) { m.makeObs() }
    G.enemies = []; G.pend = []; G.P.x = m.rnd(80, m.AW - 80); G.P.y = m.rnd(80, m.AH - 80); G.P.vx = G.P.vy = 0; G.fuel = 30;
    if (G.obs.some(o => Math.hypot(o.x - G.P.x, o.y - G.P.y) < o.r + G.P.r)) continue;
    G.spawnT = 0; G.wave = 5; const before = 0; G.state = 'play';
    // run just the spawn part: one update with pend timers frozen afterwards
    m.update(1/30); G.state = 'pause';
    if (!G.pend.length) { c.failed++; continue }
    for (const s of G.pend) {
      c.samples++; const d = Math.hypot(s.x - G.P.x, s.y - G.P.y); c.minD = Math.min(c.minD, d); if (d < 280) c.tooClose++;
      c.dist[Math.min(3, Math.floor((d - 280) / 120))]++;
      if (G.obs.some(o => Math.hypot(o.x - s.x, o.y - s.y) < o.r + 17)) c.inObs++;
      for (const r of G.ramps) { const dx = s.x - r.x, dy = s.y - r.y, u = dx * r.c + dy * r.s, v = -dx * r.s + dy * r.c; if (u > -17 && u < r.L + 17 && Math.abs(v) < r.W / 2 + 17) c.onRampBody++; if (m.inLane(r, s.x, s.y, 0)) c.onRampLane++ }
      if ((G.oil || []).some(o => Math.hypot(o.x - s.x, o.y - s.y) < o.r)) c.onOil++;
      if ((G.pads || []).some(p => Math.hypot(p.x - s.x, p.y - s.y) < m.PUMP_R)) c.onPad++;
      if (crane(s.x, s.y)) c.inCraneLane++;
      if (s.x < m.EDGE + 17 || s.x > m.AW - m.EDGE - 17 || s.y < m.EDGE + 17 || s.y > m.AH - m.EDGE - 17) c.outside++;
    }
  }
  c.minD = Math.round(c.minD); return c;
}
"""

CRANELAPS = r"""
({ laps }) => {
  // crane over real laps (kiting bot, invulnerable): first swing time after GO, swings per lap, gap, hits on the player, R spread
  const m = M, G = m.G, out = { laps: 0, swings: 0, hits: 0, firstSwing: [], gaps: [], R: [], enemyKills: 0, lapsWithSwing: 0, warnSec: [] };
  for (let L = 0; L < laps; L++) {
    m.start(1); G.state = 'pause'; G.wave = 2 + (L % 10); m.nextWave(); G.state = 'pause';
    let goT = null, last = null, prev = 'idle', f = 0, any = false, hitThis = false, wt = null;
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) {
      const hp = G.P.hp, alive = G.enemies.length; BOT.run(1, 'kite'); if (goT == null && G.startT <= 0) goT = G.time;
      const C = G.crane;
      if (C.st === 'warn' && prev === 'idle') { const t = G.time - goT; if (!any) out.firstSwing.push(+t.toFixed(1)); else out.gaps.push(+(t - last).toFixed(1)); last = t; any = true; out.swings++; out.R.push(Math.round(C.R)); wt = G.time }
      if (C.st === 'swing' && prev === 'warn') out.warnSec.push(+(G.time - wt).toFixed(2));
      if (C.st === 'swing' && C.hit.has(G.P) && !hitThis) { out.hits++; hitThis = true } if (C.st === 'idle') hitThis = false;
      prev = C.st; G.P.hp = G.S.maxhp;
    }
    out.laps++; if (any) out.lapsWithSwing++;
  }
  const R = out.R.sort((a, b) => a - b); out.Rq = [R[0], R[Math.floor(R.length / 2)], R[R.length - 1]]; delete out.R;
  out.firstSwing = out.firstSwing.sort((a, b) => a - b); out.firstSwingRange = [out.firstSwing[0], out.firstSwing[out.firstSwing.length - 1]]; delete out.firstSwing;
  out.gapRange = [Math.min(...out.gaps), Math.max(...out.gaps)]; delete out.gaps; out.warnRange = [Math.min(...out.warnSec), Math.max(...out.warnSec)]; delete out.warnSec;
  return out;
}
"""

AIR = r"""
() => {
  // airborne: which hits still land? (bullets, rams, crane, spawn marker, harvester blades)
  const m = M, G = m.G, out = {};
  ARENA(1, 5, []); G.P.air = true; G.P.z = 30; G.P.vz = 0; const hp0 = G.P.hp; G.ebul.push({ x: 1000, y: 680, vx: 0, vy: 0, life: 1, dmg: 20 }); m.update(0); G.state = 'play'; m.update(1/60); G.state = 'pause'; out.bulletAtZ30 = +(hp0 - G.P.hp).toFixed(1);
  ARENA(1, 5, []); G.P.air = true; G.P.z = 30; G.P.vz = 0; const hp1 = G.P.hp; G.pend = [{ x: 1000, y: 680, t: 0, max: 1, type: 'rust' }]; G.state = 'play'; m.update(1/60); G.state = 'pause'; out.spawnUnderAirborne = +(hp1 - G.P.hp).toFixed(1);
  // land on a car: crush damage and the bounce
  ARENA(1, 5, []); const e = DUMMY('rust', 1000, 680); e.hp = e.max = 1e6; G.P.x = 1000; G.P.y = 680; G.P.air = true; G.P.z = 20; G.P.vz = -200; G.P.airT = .5; const hp2 = G.P.hp; step(3, 1/30, []);
  out.crush = { dealt: Math.round(1e6 - e.hp), selfDmg: +(hp2 - G.P.hp).toFixed(1), bouncedUp: G.P.air || G.P.z > 0 };
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6misc2')
        await g.ev(BOTJS); await g.start(1); await g.ev(SETUP)
        out = {}
        out['menuRoute'] = await g.ev(MENUROUTE); print('MENUROUTE', json.dumps(out['menuRoute']), flush=True)
        await g.ev("() => { M.clearRun() }")
        out['driftSpam'] = [await g.ev(DRIFTSPAM, {'pattern': p}) for p in ['short', 'long']]; print('DRIFTSPAM', json.dumps(out['driftSpam']), flush=True)
        await g.shot('v6_log_driftspam.png')
        out['spawns'] = await g.ev(SPAWNS, 5000); print('SPAWNS', json.dumps(out['spawns']), flush=True)
        out['air'] = await g.ev(AIR); print('AIR', json.dumps(out['air']), flush=True)
        out['crane'] = await g.ev(CRANELAPS, {'laps': 30}); print('CRANE', json.dumps(out['crane']), flush=True)
        # blur and visibility pause during play
        await g.ev("() => { M.start(0); M.G.state = 'play' }"); await g.page.wait_for_timeout(300)
        await g.ev("window.dispatchEvent(new Event('blur'))"); await g.page.wait_for_timeout(200)
        out['blur'] = await g.ev("() => ({ state: M.G.state, pauseShown: !document.getElementById('pause').classList.contains('hide'), keys: Object.values(M.G.keys).filter(Boolean).length })")
        print('BLUR', out['blur'])
        out['errs'] = g.errs
        json.dump(out, open('results_v6_misc2.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
