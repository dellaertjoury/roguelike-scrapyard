# v5 collisions (every obstacle type, speeds/angles, nitro, tunnelling, stuck), crash damage table,
# oil (spin, control, enemies, placement), gas pump (hp, hits, blast, wreck).
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game

SETUP = r"""() => {
window.ARENA = (car = 0, lap = 1, parts = []) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause';
  for (const [slot, id, l] of parts) G.build[slot] = { id, lvl: l }; m.recompute();
  G.wave = lap - 1; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.spawnT = 1e9; G.pumpT = 1e9; G.crane.t = 1e9;
  G.obs = []; G.ramps = []; G.oil = []; G.cones = []; G.pend = []; G.enemies = []; G.W.mg = G.W.mg2 = G.W.mines = G.W.saw = 0; G.fuel = 999;
  G.P.slideT = 0; G.P.stun = 0; G.P.inv = 0; return G;
}; return 1 }
"""

CRASH = r"""
({ kind, r, v, ang, boost, car }) => {
  const G = ARENA(car); const P = G.P, top = G.S.top;
  const o = { x: 1000, y: 680, r, k: kind, v: 0 }; if (kind === 'tower') o.h = 9999; if (kind === 'rt') o.h = 14; G.obs = [o];
  if (kind === 'pump') { G.obs = []; G.pump = { x: 1000, y: 680, res: 30, got: 0, empty: false, hp: 100, id: 1 } }
  const R = (kind === 'pump' ? 18 : r) + P.r + 40;
  P.a = ang; P.x = 1000 - Math.cos(ang) * R; P.y = 680 - Math.sin(ang) * R; P.nitro = 1; P.hp = G.S.maxhp;
  // offset sideways for glancing hits: aim so the line passes at 'off' from the centre
  const hp0 = P.hp; let minD = 1e9, vIn = null, out = null, frames = 0, hitF = null;
  for (let i = 0; i < 60; i++) {
    if (hitF == null) { P.vx = Math.cos(ang) * v; P.vy = Math.sin(ang) * v; P.a = ang }
    const keys = hitF == null ? (boost ? ['ShiftLeft', 'KeyW'] : (v >= top - 1 ? ['KeyW'] : [])) : [];
    step(1, 1/30, keys); frames++;
    const d = kind === 'pump' ? Math.hypot(P.x - 1000, P.y - 680) - 18 - P.r : Math.hypot(P.x - 1000, P.y - 680) - r - P.r; minD = Math.min(minD, d);
    if (hitF == null && (P.x - 1000) * Math.cos(ang) + (P.y - 680) * Math.sin(ang) > -(R - 30) && (Math.abs(d) < 3 || P.hp < hp0)) { hitF = i }
    if (hitF != null && i === hitF + 6) { out = Math.hypot(P.vx, P.vy) }
  }
  const passed = (P.x - 1000) * Math.cos(ang) + (P.y - 680) * Math.sin(ang) > 0 && Math.hypot(P.x - 1000, P.y - 680) > 5;
  return { kind, car: G.car.id, v, boost: !!boost, dmg: +(hp0 - P.hp).toFixed(2), minGap: +minD.toFixed(1), reboundSpeed: out == null ? null : Math.round(out), passedThrough: passed, nan: !isFinite(P.x + P.y), pumpHp: G.pump ? +G.pump.hp.toFixed(1) : null, pumpBroken: G.pump ? !!G.pump.broken : null, stun: +(P.stun || 0).toFixed(2) };
}
"""

# fling the player at very high speed (knockback-like, no throttle) at small obstacles and ramp sides: tunnelling?
TUNNEL = r"""
({ target, v, ang }) => {
  const G = ARENA(2); const P = G.P;
  if (target === 'rt') G.obs = [{ x: 1000, y: 680, r: 13, k: 'rt', h: 14 }];
  if (target === 'hay') G.obs = [{ x: 1000, y: 680, r: 25, k: 'hay' }];
  if (target === 'ramp') { const d = Math.PI / 2, c = Math.cos(d), s = Math.sin(d); G.ramps = [{ x: 1000, y: 600, d, c, s, L: 150, W: 130, H: 30, cx: 1000, cy: 675, lx: 1000, ly: 920, run: 400 }] } // ramp pointing +y, side faces at x = 1000 +- 65
  if (target === 'wall') {}
  const sx = target === 'wall' ? 1800 : 1000 - Math.cos(ang) * 200, sy = target === 'wall' ? 680 : (target === 'ramp' ? 700 : 680) - Math.sin(ang) * 200;
  P.x = sx; P.y = sy; P.a = ang; P.vx = Math.cos(ang) * v; P.vy = Math.sin(ang) * v;
  let inside = 0, maxPen = 0, through = false, track = [];
  for (let i = 0; i < 40; i++) {
    step(1, 1/30, []);
    if (target === 'rt' || target === 'hay') { const b = G.obs[0], d = Math.hypot(P.x - b.x, P.y - b.y); if (d < b.r + P.r - .5) { inside++; maxPen = Math.max(maxPen, b.r + P.r - d) } }
    if (target === 'ramp') { const r = G.ramps[0], u = (P.x - r.x) * r.c + (P.y - r.y) * r.s, w = -(P.x - r.x) * r.s + (P.y - r.y) * r.c; if (u > 0 && u < r.L && Math.abs(w) < r.W / 2 && P.z < r.H * u / r.L - 8) inside++ }
    if (target === 'wall') { if (P.x > m_AW() - 34 - P.r + .5) { inside++; maxPen = Math.max(maxPen, P.x - (m_AW() - 34 - P.r)) } }
  }
  function m_AW() { return M.AW }
  if (target !== 'wall') through = (P.x - 1000) * Math.cos(ang) > 60 || (target === 'ramp' && P.x > 1000 + 65 + P.r);
  return { target, v, inside, maxPen: +maxPen.toFixed(1), through, end: [Math.round(P.x), Math.round(P.y)], z: +P.z.toFixed(1), nan: !isFinite(P.x + P.y) };
}
"""

OIL = r"""
({ steer, boost, v, car }) => {
  const G = ARENA(car); const P = G.P;
  G.oil = [{ x: 1000, y: 680, r: 60, a: 0, seed: 1 }];
  P.x = 820; P.y = 680; P.a = 0; P.vx = v; P.vy = 0;
  let onT = 0, maxYawRate = 0, a0 = P.a, aExit = null, tExit = null, minSp = 1e9, prevA = P.a, recov = null, track = [];
  for (let i = 0; i < 150; i++) {
    const oily = M.onOil(P.x, P.y);
    let keys = ['KeyW']; if (boost && i < 40) keys.push('ShiftLeft');
    // counter-steer: steer against the spin while it lasts, then point back at +x
    if (steer === 'counter') { const err = M.angDiff(0, P.a); if (err > .1) keys.push('KeyD'); else if (err < -.1) keys.push('KeyA') }
    if (steer === 'into') keys.push('KeyD');
    step(1, 1/30, keys);
    const yr = Math.abs(M.angDiff(P.a, prevA)) * 30; prevA = P.a; if (P.oilT > 0) { onT += 1 / 30; maxYawRate = Math.max(maxYawRate, yr) }
    if (oily) minSp = Math.min(minSp, P.sp);
    if (tExit == null && P.oilT <= 0 && onT > 0) { tExit = i; aExit = P.a }
    if (tExit != null && recov == null && Math.abs(M.angDiff(Math.atan2(P.vy, P.vx), P.a)) < .15 && Math.abs(M.angDiff(P.a, 0)) < .3) recov = +((i - tExit) / 30).toFixed(2);
  }
  return { car: G.car.id, steer, boost: !!boost, v, slipSec: +onT.toFixed(2), maxYawDegPerSec: Math.round(maxYawRate * 180 / Math.PI), headingChangeDeg: aExit == null ? null : Math.round(M.angDiff(aExit, a0) * 180 / Math.PI),
    minSpeedOnOil: Math.round(minSp), recoverSec: recov, endHeadingDeg: Math.round(M.angDiff(P.a, 0) * 180 / Math.PI), end: [Math.round(P.x), Math.round(P.y)] };
}
"""

OILENEMY = r"""
() => {
  // enemies driving across a slick: how much do they spin, do they recover
  const G = ARENA(1, 3); const P = G.P; P.x = 1600; P.y = 680; G.oil = [{ x: 1000, y: 680, r: 60, a: 0, seed: 1 }];
  const out = [];
  for (const type of ['rust', 'spit', 'thief']) {
    G.enemies = []; G.pend = [{ x: 600, y: 680, t: 0, max: 1, type }]; step(1, 1/30, []); const e = G.enemies[0]; e.hp = e.max = 1e6; e.a = 0; e.vx = e.spd; e.vy = 0; e.cd = 1e9;
    let maxSpin = 0, on = 0, a0 = e.a, prev = e.a, aExit = null;
    for (let i = 0; i < 90; i++) { P.x = 1600; P.y = 680; P.vx = P.vy = 0; step(1, 1/30, []); const yr = Math.abs(M.angDiff(e.a, prev)) * 30; prev = e.a; if (e.oilT > 0) { on++; maxSpin = Math.max(maxSpin, yr) } else if (on && aExit == null) aExit = e.a }
    out.push({ type, spd: Math.round(e.spd), oilFrames: on, maxYawDegPerSec: Math.round(maxSpin * 180 / Math.PI), headingChangeDeg: aExit == null ? null : Math.round(M.angDiff(aExit, a0) * 180 / Math.PI), reachedPlayer: Math.hypot(e.x - 1600, e.y - 680) < 120 });
  }
  return out;
}
"""

# oil / obstacle / cone / pump-pad placement over many generated layouts
GEN = r"""
(n) => {
  const m = M, G = m.G; const HAND = { x: m.GATE.x + 70, y: m.AH - 213, a0: -1.62, a1: -.12, len: 680, r: 90 };
  const onHand = (x, y, r) => { const dx = x - HAND.x, dy = y - HAND.y, d = Math.hypot(dx, dy), ang = Math.atan2(dy, dx); if (d < HAND.len + r && ang > HAND.a0 && ang < HAND.a1) return true;
    return [HAND.a0, HAND.a1].some(a => { const c = Math.cos(a), s = Math.sin(a), u = m.clamp(dx * c + dy * s, 0, HAND.len); return Math.hypot(dx - c * u, dy - s * u) < HAND.r + r }) };
  const crane = (x, y, mm) => Math.abs(Math.hypot(x - m.CRANE.x, y - m.CRANE.y) - 900) < 85 + mm;
  const inRamp = (r, x, y, mm) => { const dx = x - r.x, dy = y - r.y, u = dx * r.c + dy * r.s, v = -dx * r.s + dy * r.c; return u > -mm && u < r.L + mm && Math.abs(v) < r.W / 2 + mm };
  const c = { layouts: n, oil: 0, oilOnPad: 0, oilOnRamp: 0, oilOnHand: 0, oilInCrane: 0, oilOnObs: 0, oilOverlap: 0, oilCount: {}, ramps: { 0: 0, 1: 0, 2: 0 }, obsOnHand: 0, obsInCrane: 0, conesInObs: 0, conesOnOil: 0, padsOnOil: 0, padCount: {}, obsKinds: {}, towerMoves: 0, obsOverlap: 0, rampLandingOutside: 0, rampLaunchToWallMin: 1e9, narrowGaps: 0, hayRows: 0, spawnOnOil: 0, spawnSamples: 0, spawnInObs: 0, spawnInPumpPost: 0 };
  G.towerPos = null;
  for (let i = 0; i < n; i++) {
    m.makeObs(); const t = G.obs.find(o => o.k === 'tower'); if (i === 0) c._tower = [t.x, t.y]; else if (t.x !== c._tower[0]) c.towerMoves++;
    c.ramps[G.ramps.length]++; c.oilCount[G.oil.length] = (c.oilCount[G.oil.length] || 0) + 1; c.padCount[G.pads.length] = (c.padCount[G.pads.length] || 0) + 1;
    for (const o of G.obs) c.obsKinds[o.k] = (c.obsKinds[o.k] || 0) + 1;
    for (const o of G.oil) {
      c.oil++;
      if (G.pads.some(p => Math.hypot(p.x - o.x, p.y - o.y) < m.PUMP_R + o.r)) c.oilOnPad++;
      if (G.ramps.some(r => inRamp(r, o.x, o.y, o.r) || Math.hypot(r.lx - o.x, r.ly - o.y) < o.r + 60)) c.oilOnRamp++;
      if (onHand(o.x, o.y, o.r)) c.oilOnHand++;
      if (crane(o.x, o.y, o.r)) c.oilInCrane++;
      if (G.obs.some(b => Math.hypot(b.x - o.x, b.y - o.y) < b.r + o.r)) c.oilOnObs++;
    }
    for (let a = 0; a < G.oil.length; a++) for (let b = a + 1; b < G.oil.length; b++) if (Math.hypot(G.oil[a].x - G.oil[b].x, G.oil[a].y - G.oil[b].y) < G.oil[a].r + G.oil[b].r) c.oilOverlap++;
    for (const o of G.obs) { if (o.k !== 'rt' && onHand(o.x, o.y, o.r)) c.obsOnHand++; if (crane(o.x, o.y, o.r)) c.obsInCrane++ }
    for (let a = 0; a < G.obs.length; a++) for (let b = a + 1; b < G.obs.length; b++) { const A = G.obs[a], B = G.obs[b], d = Math.hypot(A.x - B.x, A.y - B.y);
      if (d < A.r + B.r - 1 && !(A.k === 'rt' && B.k === 'rt') && !(A.k === 'hay' && B.k === 'hay')) c.obsOverlap++;
      if (A.k !== 'rt' && B.k !== 'rt' && !(A.k === 'hay' && B.k === 'hay') && d - A.r - B.r > 0 && d - A.r - B.r < 70) c.narrowGaps++ }
    for (const cn of G.cones) { if (G.obs.some(b => Math.hypot(b.x - cn.hx, b.y - cn.hy) < b.r + 8)) c.conesInObs++; if (G.oil.some(o => Math.hypot(o.x - cn.hx, o.y - cn.hy) < o.r)) c.conesOnOil++ }
    for (const r of G.ramps) { if (r.lx < m.EDGE || r.lx > m.AW - m.EDGE || r.ly < m.EDGE || r.ly > m.AH - m.EDGE) c.rampLandingOutside++; c.rampLaunchToWallMin = Math.min(c.rampLaunchToWallMin, Math.round(r.run)) }
  }
  delete c._tower; return c;
}
"""

PUMP = r"""
({ v, car, boost }) => {
  // hits needed to blow a pump up by ramming it head-on at speed v, backing off between hits
  const G = ARENA(car); const P = G.P; G.pump = { x: 1000, y: 680, res: 30, got: 0, empty: false, hp: 100, id: 1 };
  const hits = []; let n = 0;
  for (let k = 0; k < 12 && !G.pump.broken; k++) {
    P.x = 1000 - 140; P.y = 680; P.a = 0; P.nitro = 1; const h0 = G.pump.hp, hp0 = P.hp;
    for (let i = 0; i < 40; i++) { if (Math.hypot(P.x - 1000, P.y - 680) > 18 + P.r + 2) { P.vx = v; P.vy = 0; P.a = 0 } step(1, 1/30, boost ? ['ShiftLeft', 'KeyW'] : []); if (G.pump.hp < h0 || G.pump.broken) break }
    hits.push(+(h0 - G.pump.hp).toFixed(1)); n++; P.hp = G.S.maxhp; G.time += 1;
  }
  return { car: G.car.id, v, boost: !!boost, hitsToBreak: G.pump.broken ? n : null, dmgPerHit: hits[0], hits };
}
"""

BLAST = r"""
() => {
  // explosion: player and enemies at several distances; damage, knockback speed; wreck: fuel, post
  const out = { player: [], enemies: [] };
  for (const d of [30, 60, 100, 150, 200, 250, 290, 320]) {
    const G = ARENA(1, 5); const P = G.P; G.pump = { x: 1000, y: 680, res: 30, got: 0, empty: false, hp: 1, id: 1 };
    P.x = 1000 - d; P.y = 680; P.vx = P.vy = 0; P.a = 0; const hp0 = P.hp;
    G.pend = [{ x: 1000 + d, y: 680, t: 0, max: 1, type: 'rust' }]; step(1, 1/30, []); const e = G.enemies[0]; e.hp = e.max = 1e6; e.x = 1000 + d; e.y = 680; e.vx = e.vy = 0; e.cd = 1e9; e.spd = 0;
    // a second car rams the pump to set it off (so the player is not the trigger)
    G.pend = [{ x: 1000, y: 680 - 70, t: 0, max: 1, type: 'thief' }]; step(1, 1/30, []); const tr = G.enemies[1]; tr.x = 1000; tr.y = 680 - 60; tr.vx = 0; tr.vy = 200; tr.hp = tr.max = 1e6; tr.cd = 1e9;
    let k = 0; while (!G.pump.broken && k++ < 30) { tr.vx = 0; tr.vy = 200; e.x = 1000 + d; e.y = 680; e.vx = e.vy = 0; step(1, 1/30, []) }
    const pv = Math.hypot(P.vx, P.vy), ev = Math.hypot(e.vx, e.vy), ehp = 1e6 - e.hp;
    out.player.push({ d, broken: !!G.pump.broken, dmg: +(hp0 - P.hp).toFixed(1), kick: Math.round(pv), slideT: +(P.slideT || 0).toFixed(2) });
    out.enemies.push({ d, dmg: Math.round(ehp), kick: Math.round(ev) });
  }
  // wreck behaviour: fuel from pad, post radius, re-explosion
  const G = ARENA(1, 5); const P = G.P; G.pump = { x: 1000, y: 680, res: 30, got: 0, empty: false, hp: 1, id: 1 };
  P.x = 1000 - 200; P.y = 680; P.vx = 300; P.a = 0; let k = 0; while (!G.pump.broken && k++ < 40) { P.vx = Math.max(P.vx, 250); step(1, 1/30, ['KeyW']) }
  P.x = 1000 - 80; P.y = 680; P.vx = P.vy = 0; G.fuel = 10; const f0 = G.fuel; step(90, 1/30, []);
  out.wreck = { broken: G.pump.broken, empty: G.pump.empty, fuelGainOnPad: +(G.fuel - f0 + 3).toFixed(2), debris: (G.pump.debris || []).length };
  // post still solid?
  P.x = 1000 - 100; P.y = 680; P.vx = 200; P.vy = 0; P.a = 0; let minD = 1e9; for (let i = 0; i < 30; i++) { if (i < 12) P.vx = 200; step(1, 1/30, []); minD = Math.min(minD, Math.hypot(P.x - 1000, P.y - 680)) }
  out.wreck.minDistToPost = Math.round(minD); out.wreck.postR = M.PUMP_POST * .7; out.wreck.playerR = P.r;
  // blast near the wall: player between pump and wall/tyre pile, does anything end up inside?
  const G2 = ARENA(0, 5); const P2 = G2.P; G2.pump = { x: 1900, y: 680, res: 30, got: 0, empty: false, hp: 1, id: 1 }; G2.obs = [{ x: 1940, y: 600, r: 30, k: 'tire', v: 0 }];
  P2.x = 1945; P2.y = 680; P2.vx = P2.vy = 0; G2.pend = [{ x: 1900, y: 620, t: 0, max: 1, type: 'rust' }]; step(1, 1/30, []); const e2 = G2.enemies[0]; e2.x = 1915; e2.y = 640; e2.hp = e2.max = 1e6; e2.cd = 1e9;
  G2.pend = [{ x: 1900, y: 780, t: 0, max: 1, type: 'thief' }]; step(1, 1/30, []); const tr2 = G2.enemies[1]; tr2.hp = tr2.max = 1e6; tr2.cd = 1e9;
  let inside = 0, k2 = 0, maxOut = 0; while (k2++ < 60) { if (!G2.pump.broken) { tr2.x = 1900; tr2.y = 740; tr2.vx = 0; tr2.vy = -220 } step(1, 1/30, []);
    for (const o of [P2, e2]) { if (o.x > M.AW - M.EDGE - o.r + .5 || G2.obs.some(b => Math.hypot(b.x - o.x, b.y - o.y) < b.r + o.r - .5)) inside++; maxOut = Math.max(maxOut, o.x - (M.AW - M.EDGE - o.r)) } }
  out.wallBlast = { broken: !!G2.pump.broken, framesInside: inside, maxPastWall: +maxOut.toFixed(1), player: [Math.round(P2.x), Math.round(P2.y)], enemy: [Math.round(e2.x), Math.round(e2.y)] };
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5collide')
        await g.start(0); await g.ev(SETUP)
        out = {'crash': [], 'tunnel': [], 'oil': [], 'pump': []}
        for car in [0, 2]:
            for kind, r in [('pallet', 36), ('tower', 58), ('tire', 34), ('hay', 27), ('rt', 13), ('pump', 0)]:
                for v, boost in [(60, 0), (100, 0), (140, 0), (200, 0), (285 if car == 0 else 215, 0), (400, 1)]:
                    for ang in [0, 0.8]:
                        rr = await g.ev(CRASH, {'kind': kind, 'r': r, 'v': v, 'ang': ang, 'boost': bool(boost), 'car': car}); rr['ang'] = ang; out['crash'].append(rr); print('CRASH', json.dumps(rr))
        for target in ['rt', 'hay', 'ramp', 'wall']:
            for v in [300, 600, 900, 1200, 1600]:
                ang = 0 if target != 'ramp' else 0
                r = await g.ev(TUNNEL, {'target': target, 'v': v, 'ang': ang}); out['tunnel'].append(r); print('TUNNEL', json.dumps(r))
        for car in [0, 1, 2]:
            for steer, boost in [('none', 0), ('counter', 0), ('into', 0), ('none', 1), ('counter', 1)]:
                r = await g.ev(OIL, {'steer': steer, 'boost': bool(boost), 'v': 220 if car < 2 else 200, 'car': car}); out['oil'].append(r); print('OIL', json.dumps(r))
        out['oilEnemy'] = await g.ev(OILENEMY); print('OILENEMY', json.dumps(out['oilEnemy']))
        out['gen'] = await g.ev(GEN, 2000); print('GEN', json.dumps(out['gen']))
        for car in [0, 1, 2]:
            for v, boost in [(60, 0), (100, 0), (150, 0), (200, 0), ([285, 255, 215][car], 0), (380, 1)]:
                r = await g.ev(PUMP, {'v': v, 'car': car, 'boost': bool(boost)}); out['pump'].append(r); print('PUMP', json.dumps(r))
        out['blast'] = await g.ev(BLAST); print('BLAST', json.dumps(out['blast']))
        out['errs'] = g.errs
        json.dump(out, open('results_v5_collide.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
