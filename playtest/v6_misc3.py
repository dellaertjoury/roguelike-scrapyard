# v6 misc part 3: ramp jumps (airtime, launch cap, landing on a car = crush), message history per lap with
# row identity (laps 1-8, HUD running), quitting during the countdown / on an elite lap.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
SETUP = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v6_parts.py')).read().split('SETUP = r"""')[1].split('"""')[0]

JUMP = r"""
() => {
  const m = M, G = m.G, out = [];
  for (const car of [0, 1, 2]) for (const nitro of [false, true]) for (const target of [false, true]) {
    ARENA(car, 3, []); const d = 0, c = 1, s = 0; const r = { x: 600, y: 680, d, c, s, L: 150, W: 130, H: 30, cx: 675, cy: 680, lx: 920, ly: 680, run: m.AW - m.EDGE - 750 }; G.ramps = [r];
    let e = null; if (target) { e = DUMMY('rust', 1500, 300); e.hp = e.max = 1e6 }
    G.P.x = 250; G.P.y = 680; G.P.a = 0; G.P.vx = 0; G.P.vy = 0; G.P.nitro = 1;
    let launched = null, landed = null, airT = 0, maxZ = 0, sc0 = G.scrap, crushDealt = 0, bounce = false, landX = null;
    for (let i = 0; i < 200; i++) {
      if (e && launched && !landed) { // park the car where we are going to land
        const P = G.P, tl = 2 * P.vz / 560; e.x = P.x + P.vx * (tl - 0) * .0 + 0; }
      const keys = ['KeyW']; if (nitro && !launched) keys.push('ShiftLeft');
      const wasAir = G.P.air; step(1, 1/30, keys);
      if (!wasAir && G.P.air && !launched) { launched = { x: Math.round(G.P.x), v: Math.round(Math.hypot(G.P.vx, G.P.vy)), vz: Math.round(G.P.vz) };
        if (e) { const P = G.P, T = 2 * P.vz / 560; HOLD([e], [[P.x + P.vx * T, 680]]) } }
      if (e && launched && !landed) HOLD([e], [[e.x, 680]]);
      if (G.P.air) { maxZ = Math.max(maxZ, G.P.z) }
      if (wasAir && !G.P.air && launched && !landed) { landed = { x: Math.round(G.P.x), airT: +G.P.airT.toFixed(2) }; landX = G.P.x; if (e) crushDealt = Math.round(1e6 - e.hp) }
      if (landed && i > 0 && G.P.air && G.P.crushJump) bounce = true;
      if (landed && !G.P.air && i > 120) break;
    }
    out.push({ car: G.car.id, nitro, target, launched, landed, flight: landed && launched ? landed.x - launched.x : null, maxZ: Math.round(maxZ), scrapFromAir: G.scrap - sc0, crushDealt, bounce, wallDist: landed ? Math.round(m.AW - m.EDGE - landX) : null });
  }
  return out;
}
"""

LOGRUN = r"""
async ({ car, laps }) => {
  const m = M, G = m.G, UI = await import('/src/ui.js');
  m.start(car); G.state = 'pause'; UI.show(null);
  const seen = new Set(), perLap = []; let dup = 0;
  const banners = {};
  for (let L = 0; L < laps; L++) {
    const w = G.wave, rows = []; let f = 0; const t0 = G.time;
    const grab = () => { for (const r of G.log || []) if (!seen.has(r)) { seen.add(r); rows.push(r) } };
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) { BOT.run(1, 'kite'); G.P.hp = G.S.maxhp; UI.hud(); grab() }
    UI.hud(); grab();
    const kinds = {}; for (const r of rows) { const k = r.s.replace(/[\d.,]+/g, '#'); kinds[k] = (kinds[k] || 0) + 1 }
    const bl = rows.filter(r => /TOERTJE|Zonder nafte|Elite/.test(r.s)); for (const r of bl) { const k = r.lap + ':' + r.s; banners[k] = (banners[k] || 0) + 1 }
    perLap.push({ lap: w, lapSec: +(G.time - t0).toFixed(1), lines: rows.length, perMin: +(rows.length / ((G.time - t0) / 60)).toFixed(1), wrongLap: rows.filter(r => r.lap !== w).map(r => r.lap + ' ' + r.s), timeMax: +Math.max(...rows.map(r => r.t)).toFixed(1), kinds });
    if (G.state !== 'shop') break;
    m.nextWave(); G.state = 'pause'; UI.show(null);
  }
  const dupBanners = Object.entries(banners).filter(([k, v]) => v > 1);
  return { car, perLap, dupBanners, logCap: G.log.length };
}
"""

QUIT = r"""
() => {
  const m = M, G = m.G, out = {};
  // quit during the countdown on an elite lap (lap 5): same lap, elite queued again, banner?
  m.start(1); G.state = 'pause'; G.wave = 4; m.nextWave(); G.state = 'pause'; step(20, 1/30, []);
  const sc0 = G.scrap; G.state = 'pause'; m.quitLap(); let k = 0; while (G.state !== 'shop' && k++ < 200) m.update(1/30);
  const off = G.offer.map(o => o.id).join();
  m.nextWave(); G.state = 'pause'; out.eliteRetry = { wave: G.wave, eliteDue: G.eliteDue, banner: G.banner.elite, sameShopNextVisit: null };
  step(100, 1/30, []); out.eliteRetry.eliteSpawned = G.enemies.some(e => e.elite) || G.pend.some(p => p.elite);
  // after a retry, the next real lap end rolls a fresh shop
  G.fuel = .001; G.state = 'play'; k = 0; while (G.state !== 'shop' && k++ < 300) { G.P.hp = G.S.maxhp; m.update(1/30) } out.eliteRetry.freshShopAfterRealLap = G.offer.map(o => o.id).join() !== off; out.eliteRetry.waveAfter = G.wave;
  // quit is refused outside play/pause
  G.state = 'shop'; m.quitLap(); out.quitInShop = { state: G.state, wave: G.wave };
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6misc3')
        await g.ev(BOTJS); await g.start(1); await g.ev(SETUP)
        out = {}
        if os.environ.get('ONLY') == 'quit':
            print('QUIT', json.dumps(await g.ev(QUIT))); await b.close(); return
        out['jump'] = await g.ev(JUMP)
        for r in out['jump']: print('JUMP', json.dumps(r), flush=True)
        out['quit'] = await g.ev(QUIT); print('QUIT', json.dumps(out['quit']), flush=True)
        out['log'] = await g.ev(LOGRUN, {'car': 2, 'laps': 8})
        for l in out['log']['perLap']: print('LOG', json.dumps(l), flush=True)
        print('DUPBANNERS', out['log']['dupBanners'], 'cap', out['log']['logCap'])
        out['errs'] = g.errs
        json.dump(out, open('results_v6_misc3.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
