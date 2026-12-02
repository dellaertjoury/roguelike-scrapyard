# v6 misc checks: thieves (one hose at a time, 3.5 s cooldown set on hook, 9 L/lap cap), lethal hit on the frame the tank
# runs dry (every damage source), settle() after car-car shoves (walls / piles / pit intro), pit hand-over per car,
# scrap pickup popup + history aggregation, message history over real laps (UI.hud running), floating text size.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
SETUP = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v6_parts.py')).read().split('SETUP = r"""')[1].split('"""')[0]

THIEF = r"""
({ n, lap, mode }) => {
  // n thieves around a player that is parked (or circling slowly); 40 s; who hooks when, how much goes
  const m = M, G = m.G; ARENA(1, lap, []); G.fuel = 30; G.tank = 30; G.stolen = 0; G.hoseCd = 0;
  const es = []; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; es.push(DUMMY('thief', 1000 + Math.cos(a) * 220, 680 + Math.sin(a) * 220, 1e6)) }
  for (const e of es) { e.spd = D.ENEMY(lap).thief.spd; e.cd = 1 }
  const hooks = [], drops = []; let maxHoses = 0, sameFrameHooks = 0; const was = new Map();
  for (let i = 0; i < 30 * 40; i++) {
    G.fuel = Math.max(G.fuel, 5); // keep the lap alive; we only count what is stolen
    const keys = mode === 'circle' ? ['KeyW', 'KeyD'] : [];
    if (mode === 'circle' && G.P.sp > 120) keys.shift();
    step(1, 1/30, keys);
    let newHooks = 0;
    for (const e of es) { const h = !!e.hose; if (h && !was.get(e)) { hooks.push(+(G.time).toFixed(2)); newHooks++ } if (!h && was.get(e)) drops.push(+(G.time).toFixed(2)); was.set(e, h) }
    if (newHooks > 1) sameFrameHooks++;
    maxHoses = Math.max(maxHoses, es.filter(e => e.hose).length);
  }
  const t0 = hooks[0] || 0;
  return { n, lap, mode, stolenTotal: +(G.stolen || 0).toFixed(2), perThief: es.map(e => +((e.stolen || 0) + (e.siph || 0)).toFixed(2)), hooks: hooks.map(t => +(t - t0).toFixed(2)), hoseOnAtEnd: es.filter(e => e.hose).length, siphonFlag: !!G.siphon, hookedSiph: es.filter(e => e.hose).map(e => +e.siph.toFixed(2)), drops: drops.map(t => +(t - t0).toFixed(2)), maxHoses, sameFrameHooks, cap: m.THEFT_CAP };
}
"""

THIEFKILL = r"""
() => {
  // thief killed while hooked: the fuel comes back as a can; does the lap cap still count it? cooldown?
  const m = M, G = m.G; ARENA(1, 4, []); G.fuel = 30; G.stolen = 0; G.hoseCd = 0;
  const a = DUMMY('thief', 1100, 680, 1e6), b = DUMMY('thief', 900, 760, 1e6); a.spd = b.spd = D.ENEMY(4).thief.spd; b.x = 1600; b.y = 1200;
  let k = 0; while (!a.hose && k++ < 200) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; step(1, 1/30, []) }
  step(20, 1/30, []); const siph = a.siph, hoseCd = G.hoseCd; a.hp = 1; G.bullets.push({ x: a.x, y: a.y, vx: 0, vy: 0, life: 1, dmg: 5 }); step(1, 1/30, []);
  const can = G.cans[0] ? +G.cans[0].l.toFixed(2) : null, stolenAfterKill = +(G.stolen).toFixed(2);
  // can the second thief hook right away?
  b.x = 1100; b.y = 680; let t = 0; while (!b.hose && t++ < 200) step(1, 1/30, []);
  return { siphBeforeKill: +siph.toFixed(2), hoseCdAtKill: +hoseCd.toFixed(2), canL: can, stolenAfterKill, secondHookAfterSec: +(t / 30).toFixed(2), stolenFinal: +G.stolen.toFixed(2) };
}
"""

THIEFLAPS = r"""
({ car, lap, runs }) => {
  // real laps with the kiting bot (invulnerable): stolen per lap (G.stolen), max simultaneous hoses, lap length
  const m = M, G = m.G, res = [];
  for (let r = 0; r < runs; r++) {
    m.start(car); G.state = 'pause'; G.wave = lap - 1; m.nextWave(); G.state = 'pause';
    let maxH = 0, f = 0, goT = null;
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) { BOT.run(1, 'kite'); if (G.startT <= 0 && goT == null) goT = G.time; G.P.hp = G.S.maxhp; maxH = Math.max(maxH, G.enemies.filter(e => e.hose).length) }
    res.push({ stolen: +(G.stolen || 0).toFixed(1), maxH, lapSec: +(G.time - goT - 2.8).toFixed(1), thieves: 0 });
  }
  return { car, lap, runs: res, meanStolen: +(res.reduce((a, b) => a + b.stolen, 0) / runs).toFixed(1), maxStolen: Math.max(...res.map(r => r.stolen)), meanLap: +(res.reduce((a, b) => a + b.lapSec, 0) / runs).toFixed(1) };
}
"""

LETHAL = r"""
() => {
  // the tank empties on the same frame a lethal hit lands: dead or rescued by 'out of fuel'?
  const m = M, G = m.G, out = [];
  const prep = () => { ARENA(1, 4, []); G.fuel = 1 / 30 * .5; G.P.hp = 1; G.P.inv = 0; G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0 };
  // 1 spawn landing on the player
  prep(); G.pend = [{ x: 1000, y: 680, t: 0, max: 1, type: 'rust' }]; step(1, 1/30, []); out.push({ src: 'spawn lands on you', state: G.state, hp: +G.P.hp.toFixed(1) });
  // 2 enemy bullet
  prep(); G.ebul.push({ x: 1000, y: 680, vx: 0, vy: 0, life: 1, dmg: 50 }); step(1, 1/30, []); out.push({ src: 'enemy bullet', state: G.state, hp: +G.P.hp.toFixed(1) });
  // 3 ram from a rust car
  ARENA(1, 4, []); const e = DUMMY('rust', 1300, 680); G.fuel = 1 / 30 * .5; G.P.hp = 1; G.P.inv = 0; G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; e.vx = -200; e.y = 680; e.x = 1000 + G.P.r + e.r - 4; step(1, 1/30, []); out.push({ src: 'rammed', state: G.state, hp: +G.P.hp.toFixed(1) });
  // 4 pallet crash (scenery)
  prep(); G.obs = [{ x: 1000 + 36 + G.P.r - 2, y: 680, r: 36, k: 'pallet', v: 0 }]; G.P.vx = 250; G.P.a = 0; step(1, 1/30, ['KeyW']); out.push({ src: 'tower/pallet crash', state: G.state, hp: +G.P.hp.toFixed(1) });
  G.obs = [{ x: 1000 + 58 + G.P.r - 2, y: 680, r: 58, k: 'tower', h: 9999 }]; prep(); G.obs = [{ x: 1000 + 58 + G.P.r - 2, y: 680, r: 58, k: 'tower', h: 9999 }]; G.P.vx = 250; G.P.a = 0; step(1, 1/30, ['KeyW']); out.push({ src: 'tower crash', state: G.state, hp: +G.P.hp.toFixed(1) });
  // 5 crane mid swing on you
  prep(); G.crane = { st: 'swing', t: 1.15, side: 0, from: 0, to: 1, a: 0, R: 900, hit: new Set() }; const a = (M.CRANE.ends[0] + M.CRANE.ends[1]) / 2; G.P.x = M.CRANE.x + Math.cos(a) * 900; G.P.y = M.CRANE.y + Math.sin(a) * 900; step(1, 1/30, []); out.push({ src: 'crane', state: G.state, hp: +G.P.hp.toFixed(1) });
  return out;
}
"""

SETTLE = r"""
() => {
  const m = M, G = m.G, out = [];
  // a brute-mass rust car shoves the player into the wall / a tyre pile / the tower: how deep does anything end up?
  for (const [label, ox, oy, k, r] of [['wall', null, null, null, 0], ['tire', 1000 + 30 + 30, 680, 'tire', 30], ['tower', 1000 + 58 + 25, 680, 'tower', 58], ['pallet', 1000 + 36 + 25, 680, 'pallet', 36]]) {
    for (const car of [0, 2]) {
      ARENA(car, 6, []); const P = G.P; if (k) G.obs = [{ x: ox, y: oy, r, k, v: 0, h: k === 'tower' ? 9999 : undefined }];
      if (!k) { P.x = M.AW - M.EDGE - P.r - 1; P.y = 680 } else { P.x = 1000; P.y = 680 }
      const e = DUMMY('rust', P.x - 120, 680); e.mass = 8; let maxPen = 0, maxWall = 0, prevX = P.x, jitter = 0;
      for (let i = 0; i < 60; i++) { e.vx = 400; e.vy = 0; e.a = 0; e.spd = 400; e.cd = 1e9; P.inv = 1; P.hp = G.S.maxhp; step(1, 1/30, []);
        for (const b of G.obs) maxPen = Math.max(maxPen, b.r + P.r - Math.hypot(P.x - b.x, P.y - b.y), b.r + e.r - Math.hypot(e.x - b.x, e.y - b.y));
        maxWall = Math.max(maxWall, P.x - (M.AW - M.EDGE - P.r), e.x - (M.AW - M.EDGE - e.r)); if (i > 10) jitter += Math.abs(P.x - prevX); prevX = P.x }
      out.push({ label, car: G.car.id, maxPenObs: +maxPen.toFixed(2), maxPastWall: +maxWall.toFixed(2), playerJitterU: +jitter.toFixed(1), end: [Math.round(P.x), Math.round(P.y)], nan: !isFinite(P.x + P.y + e.x) });
    }
  }
  // pit intro: car below the arena (y > AH) must not be clamped into the arena by settle()
  ARENA(1, 3, []); m.nextWave(); G.state = 'pause'; const ys = []; let jumped = false, prevY = G.P.y;
  for (let i = 0; i < 100 && G.P.intro; i++) { step(1, 1/30, []); ys.push(Math.round(G.P.y)); if (Math.abs(G.P.y - prevY) > 40) jumped = true; prevY = G.P.y }
  out.push({ label: 'pit intro', ys: ys.filter((_, i) => i % 10 === 0), jumped, handedOver: !G.P.intro });
  // a car parked on the pit lane mouth during the intro: does the intro car collide/teleport?
  ARENA(1, 3, []); const blk = DUMMY('rust', 1500, 300); m.nextWave(); G.state = 'pause'; G.enemies.push(blk); blk.x = M.GATE.x; blk.y = M.AH - 120; const ys2 = []; let j2 = false, py2 = G.P.y;
  for (let i = 0; i < 100 && G.P.intro; i++) { blk.x = M.GATE.x; blk.y = M.AH - 120; blk.vx = blk.vy = 0; blk.spd = 0; step(1, 1/30, []); ys2.push(Math.round(G.P.y)); if (Math.abs(G.P.y - py2) > 40) j2 = true; py2 = G.P.y }
  out.push({ label: 'pit intro with a car at the gate', ys: ys2.filter((_, i) => i % 10 === 0), jumped: j2, after: [Math.round(G.P.x), Math.round(G.P.y)], blocker: [Math.round(blk.x), Math.round(blk.y)], gap: Math.round(Math.hypot(G.P.x - blk.x, G.P.y - blk.y) - G.P.r - blk.r) });
  return out;
}
"""

HANDOVER = r"""
(n) => {
  // pit entry per car: speed / heading / slip at hand-over, holding throttle after GO; position spread
  const m = M, G = m.G, out = [];
  for (const car of [0, 1, 2]) {
    const rows = [];
    for (let k = 0; k < n; k++) { m.start(car); G.state = 'pause'; let f = 0, h = null; while (f++ < 200) { const intro = G.P.intro; step(1, 1/30, ['KeyW']); if (intro && !G.P.intro) { h = { sp: Math.round(G.P.sp), a: +(G.P.a * 180 / Math.PI).toFixed(1), slip: G.P.slipDeg, x: Math.round(G.P.x), y: Math.round(G.P.y), startT: G.startT, f }; break } }
      step(45, 1/30, ['KeyW']); h.after1_5s = { sp: Math.round(G.P.sp), x: Math.round(G.P.x), y: Math.round(G.P.y), hp: G.P.hp === G.S.maxhp }; rows.push(h) }
    out.push({ car: G.car.id, top: G.S.top, rows: rows.slice(0, 2), spRange: [Math.min(...rows.map(r => r.sp)), Math.max(...rows.map(r => r.sp))], frames: [...new Set(rows.map(r => r.f))], lostHp: rows.filter(r => !r.after1_5s.hp).length });
  }
  return out;
}
"""

SCRAPPOP = r"""
() => {
  const m = M, G = m.G; ARENA(1, 3, []);
  // a pile of 14 pieces around the car: one popup counting up, one history line
  const logN0 = G.log.length;
  for (let i = 0; i < 14; i++) G.scraps.push({ x: 1000 + Math.cos(i) * 60, y: 680 + Math.sin(i) * 60, vx: 0, vy: 0, v: 1, t: 1 });
  const pops = new Set(); let maxV = 0;
  for (let i = 0; i < 40; i++) { step(1, 1/30, []); for (const t of G.texts) if (/schroot/.test(t.s)) { pops.add(t); maxV = Math.max(maxV, +(t.s.match(/\d+/) || [0])[0]) } }
  const r1 = { popups: pops.size, finalText: [...pops].map(t => t.s), logLines: G.log.slice(logN0).map(r => r.s) };
  // two piles 4 s apart: two lines
  const logN1 = G.log.length; step(120, 1/30, []);
  for (let i = 0; i < 5; i++) G.scraps.push({ x: 1000, y: 690, vx: 0, vy: 0, v: 1, t: 1 }); step(30, 1/30, []);
  const r2 = { logLines: G.log.slice(logN1).map(r => r.s) };
  // pickups 2 s apart with a drift bank in between: does the scrap line keep growing above the other line?
  const logN2 = G.log.length; G.scraps.push({ x: 1000, y: 690, vx: 0, vy: 0, v: 1, t: 1 }); step(10, 1/30, []);
  M.logMsg('other message'); step(20, 1/30, []); G.scraps.push({ x: 1000, y: 690, vx: 0, vy: 0, v: 1, t: 1 }); step(10, 1/30, []);
  const r3 = { logLines: G.log.slice(logN2).map(r => r.s) };
  return { pile14: r1, twoPiles: r2, interleaved: r3 };
}
"""

LOGRUN = r"""
async ({ car, laps }) => {
  // real laps with the bot and the HUD running every frame: what ends up in the history, spam rate, lap/time stamps
  const m = M, G = m.G, UI = await import('/src/ui.js');
  m.start(car); G.state = 'pause'; UI.show(null);
  const perLap = []; let domRows = 0, maxDomRows = 0, overlong = 0;
  for (let L = 0; L < laps; L++) {
    const n0 = G.log.length, w = G.wave; let f = 0, firstT = null;
    const t0 = G.time;
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) { BOT.run(1, 'kite'); G.P.hp = G.S.maxhp; UI.hud(); const rows = document.querySelectorAll('#logList li').length; maxDomRows = Math.max(maxDomRows, rows) }
    const lines = G.log.slice(n0); const banners = lines.filter(r => / · /.test(r.s) || /TOERTJE|toertje/i.test(r.s));
    const counts = {}; for (const r of lines) { const k = r.s.replace(/[\d.,]+/g, '#'); counts[k] = (counts[k] || 0) + 1 }
    perLap.push({ lap: w, lapSec: +(G.time - t0).toFixed(1), lines: lines.length, perMin: +(lines.length / ((G.time - t0) / 60)).toFixed(1), kinds: counts, lapsWrong: lines.filter(r => r.lap !== w).map(r => [r.lap, r.s]).slice(0, 4), tMax: Math.max(...lines.map(r => r.t)), sample: lines.slice(0, 12).map(r => `${r.lap}·${r.t.toFixed(1)} ${r.s}`) });
    if (G.state !== 'shop') break;
    UI.hud(); m.nextWave(); G.state = 'pause'; UI.show(null);
  }
  const li = [...document.querySelectorAll('#logList li')].map(l => ({ text: l.textContent, clipped: l.scrollHeight > l.clientHeight + 1 || l.scrollWidth > l.clientWidth + 1 }));
  return { car, perLap, maxDomRows, domNow: li };
}
"""

FTEXT = r"""
async () => {
  // floating texts are drawn 1.4x their sim size
  const m = M, G = m.G; ARENA(1, 3, []); G.state = 'play'; G.texts = []; m.txt(G.P.x, G.P.y - 40, 'Test 20', '#fff', 20, 5); m.txt(G.P.x + 80, G.P.y, '12', '#fff', 13, 5);
  await new Promise(r => setTimeout(r, 600)); G.state = 'pause';
  return [...document.querySelectorAll('#fx div')].filter(d => d.style.display === 'block').map(d => ({ t: d.textContent, fs: d.style.fontSize }));
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6misc')
        await g.ev(BOTJS); await g.start(1); await g.ev(SETUP)
        out = {}
        if os.environ.get('ONLY') == 'settle':
            print('SETTLE', json.dumps(await g.ev(SETTLE))); await b.close(); return
        out['thief'] = []
        for n, lap, mode in [(1, 2, 'parked'), (2, 4, 'parked'), (4, 8, 'parked'), (6, 12, 'parked'), (4, 8, 'circle')]:
            r = await g.ev(THIEF, {'n': n, 'lap': lap, 'mode': mode}); out['thief'].append(r); print('THIEF', json.dumps(r), flush=True)
        out['thiefKill'] = await g.ev(THIEFKILL); print('THIEFKILL', json.dumps(out['thiefKill']), flush=True)
        out['lethal'] = await g.ev(LETHAL); print('LETHAL', json.dumps(out['lethal']), flush=True)
        out['settle'] = await g.ev(SETTLE); print('SETTLE', json.dumps(out['settle']), flush=True)
        out['handover'] = await g.ev(HANDOVER, 20); print('HANDOVER', json.dumps(out['handover']), flush=True)
        out['scrapPop'] = await g.ev(SCRAPPOP); print('SCRAPPOP', json.dumps(out['scrapPop']), flush=True)
        out['ftext'] = await g.ev(FTEXT); print('FTEXT', json.dumps(out['ftext']), flush=True)
        out['thiefLaps'] = []
        for lap in [2, 3, 5, 8, 11, 14]:
            r = await g.ev(THIEFLAPS, {'car': 1, 'lap': lap, 'runs': 4}); out['thiefLaps'].append(r); print('THIEFLAPS', json.dumps(r), flush=True)
        out['log'] = await g.ev(LOGRUN, {'car': 0, 'laps': 6}); print('LOG', json.dumps(out['log'])[:6000], flush=True)
        await g.shot('v6_log_after_laps.png')
        out['errs'] = g.errs
        json.dump(out, open('results_v6_misc.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
