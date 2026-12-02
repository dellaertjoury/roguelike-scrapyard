# v6 part effects: every weapon and part measured in the sim against what its card says (levels 1..max),
# plus tier-2/3 cards (level fitted, price with the 15% multi-level discount) and replacing a part.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game

SETUP = r"""() => {
window.ARENA = (car = 1, lap = 1, parts = []) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause';
  G.build = { }; for (const [slot, id, l] of parts) G.build[slot] = { id, lvl: l }; m.recompute(); G.P.hp = G.S.maxhp;
  G.wave = lap - 1; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.spawnT = 1e9; G.pumpT = 1e9; G.crane.t = 1e9;
  G.obs = []; G.ramps = []; G.oil = []; G.cones = []; G.pend = []; G.enemies = []; G.fuel = 999; G.tank = 999;
  G.P.slideT = 0; G.P.stun = 0; G.P.inv = 0; G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; G.P.a = 0; return G;
};
window.DUMMY = (type, x, y, hp = 1e6) => { const G = M.G; G.pend.push({ x, y, t: 0, max: 1, type }); const W0 = { ...G.W }, fx = G.fires, mn = G.mines, px = G.P.x, py = G.P.y; const spk = G.S.spikes; G.S.spikes = 0; for (const k in G.W) G.W[k] = 0; G.fires = []; G.mines = []; step(1, 1/30, []); Object.assign(G.W, W0); G.S.spikes = spk; G.fires = fx; G.mines = mn; G.P.x = px; G.P.y = py; const e = G.enemies[G.enemies.length - 1]; if (!e) { window.DFAIL = (window.DFAIL || 0) + 1; window.DSTATE = G.state + ' fuel ' + G.fuel + ' startT ' + G.startT + ' pend ' + G.pend.length + ' en ' + G.enemies.length + ' wave ' + G.wave + ' ' + type + ' ' + new Error().stack.split('\n')[2]; return null } e.hp = e.max = hp; e.cd = 1e9; e.spd = 0; e.x = x; e.y = y; e.vx = e.vy = 0; e.charge = 0; return e };
window.HOLD = (es, xs) => es.forEach((e, i) => { if (!e) return; e.x = xs[i][0]; e.y = xs[i][1]; e.vx = e.vy = 0; e.spd = 0; e.cd = 1e9; e.charge = 0 });
return 1 }"""

TESTS = r"""
async () => {
  const m = M, G = m.G, out = {};
  const desc = (id, l) => { const d = D.PART[id]; return d.w ? I18N.L().w[d.w][1](l, ...D.WSTAT[d.w](l)) : I18N.L().parts[id][1] };
  // ---- stats of every non-weapon part, level 0..max, on the muscle car (base = BASE + muscle) ----
  out.stats = {};
  for (const p of D.PARTS.filter(p => !p.w)) {
    const rows = [];
    for (let l = 0; l <= p.max; l++) { ARENA(1, 1, l ? [[p.slot, p.id, l]] : []); const S = G.S; rows.push({ l, maxhp: S.maxhp, top: +S.top.toFixed(1), accel: +S.accel.toFixed(1), grip: +S.grip.toFixed(2), turn: +S.turn.toFixed(3), mass: +S.mass.toFixed(3), ram: +S.ram.toFixed(3), armor: +S.armor.toFixed(3), dmg: +S.dmg.toFixed(3), rate: +S.rate.toFixed(3), magnet: S.magnet, regen: +S.regen.toFixed(2), driftGain: +S.driftGain.toFixed(3), exhaust: S.exhaust, spikes: S.spikes, nitroPow: +S.nitroPow.toFixed(2), nitroFill: +S.nitroFill.toFixed(2), luck: +S.luck.toFixed(2), ramGuard: +S.ramGuard.toFixed(3), tank: S.tank, pumpChance: +S.pumpChance.toFixed(2) }) }
    const base = rows[0], ch = rows.map(r => Object.fromEntries(Object.entries(r).filter(([k, v]) => k === 'l' || v !== base[k])));
    out.stats[p.id] = { desc: desc(p.id, 1), changes: ch.slice(1) };
  }
  // ---- MG / MG2 / rounds / cooler: shots per second and damage per bullet against one parked dummy ----
  out.guns = [];
  for (const [label, parts] of [['mg1', [['turret', 'mg', 1]]], ['mg2lvl', [['turret', 'mg', 2]]], ['mg3', [['turret', 'mg', 3]]], ['mg4', [['turret', 'mg', 4]]], ['mg1+rounds3', [['turret', 'mg', 1], ['hood', 'rounds', 3]]], ['mg1+cooler3', [['turret', 'mg', 1], ['hood', 'cooler', 3]]], ['mg2only1', [['turret2', 'mg2', 1]]], ['mg4+mg2_4', [['turret', 'mg', 4], ['turret2', 'mg2', 4]]]]) {
    ARENA(1, 1, parts); const e = DUMMY('rust', 1250, 680); let shots = 0; const seen = new Set();
    for (let i = 0; i < 300; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; HOLD([e], [[1250, 680]]); step(1, 1/30, []); for (const b of G.bullets) if (!seen.has(b)) { seen.add(b); shots++ } }
    const dmg = 1e6 - e.hp; out.guns.push({ label, desc: parts.map(p => desc(p[1], p[2])).join(' | '), shotsPerSec: +(shots / 10).toFixed(2), dps: +(dmg / 10).toFixed(1), dmgPerBullet: +(dmg / Math.max(1, shots)).toFixed(2) });
  }
  // MG2 picks a different target than the roof MG
  { ARENA(1, 1, [['turret', 'mg', 1], ['turret2', 'mg2', 1]]); const a = DUMMY('rust', 1200, 680), b = DUMMY('rust', 1000, 900); let ha = 0, hb = 0;
    for (let i = 0; i < 150; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; HOLD([a, b], [[1200, 680], [1000, 900]]); const A = a.hp, B = b.hp; step(1, 1/30, []); if (a.hp < A) ha++; if (b.hp < B) hb++ }
    out.mg2Split = { hitsNear: ha, hitsFar: hb, dmgNear: Math.round(1e6 - a.hp), dmgFar: Math.round(1e6 - b.hp) } }
  // ---- tesla: chain length, range, damage per zap ----
  out.tesla = [];
  for (let l = 1; l <= 4; l++) {
    ARENA(1, 1, [['roof', 'tesla', l]]); const pos = [[1150, 680], [1300, 680], [1450, 680], [1600, 680], [1750, 680], [1900, 680]]; const es = pos.map(p => DUMMY('rust', p[0], p[1]));
    let zaps = 0, firstChain = null; for (let i = 0; i < 300; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; HOLD(es, pos); step(1, 1/30, []); if (G.zaps.length && firstChain == null) firstChain = es.filter(e => e.hp < 1e6).length }
    const far = ARENA(1, 1, [['roof', 'tesla', l]]) && DUMMY('rust', 1000 + 270 + 17 + 5, 680); for (let i = 0; i < 90; i++) { G.P.x = 1000; G.P.y = 680; HOLD([far], [[1292, 680]]); step(1, 1/30, []) }
    out.tesla.push({ l, desc: desc('tesla', l), chainTargets: firstChain, hitsPerTarget: es.map(e => Math.round((1e6 - e.hp))), outOfRangeDmg: Math.round(1e6 - far.hp) });
  }
  // ---- flame: range, cone, damage per second ----
  out.flame = [];
  for (let l = 1; l <= 4; l++) {
    const R = 170 + l * 20; ARENA(1, 1, [['hood', 'flame', l]]); G.W.mg = 0;
    const pos = [[1000 + R - 5, 680], [1000 + R + 30, 680], [1000 - 120, 680], [1000 + 100, 680 + 100]]; const es = pos.map(p => DUMMY('rust', p[0], p[1]));
    for (let i = 0; i < 300; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; G.P.a = 0; HOLD(es, pos); step(1, 1/30, []) }
    out.flame.push({ l, desc: desc('flame', l), range: R, dpsAtEdge: +((1e6 - es[0].hp) / 10).toFixed(1), dpsJustOutside: +((1e6 - es[1].hp) / 10).toFixed(1), dpsBehind: +((1e6 - es[2].hp) / 10).toFixed(1), dps45deg: +((1e6 - es[3].hp) / 10).toFixed(1) });
  }
  // ---- mines: interval while driving, damage, blast radius ----
  out.mines = [];
  for (let l = 1; l <= 4; l++) {
    ARENA(1, 1, [['rear', 'mines', l]]); G.W.mg = 0; let laid = 0; const seen = new Set(), times = [];
    for (let i = 0; i < 600; i++) { G.P.y = 680; G.P.vy = 0; if (G.P.x > 1800) G.P.x = 200; step(1, 1/30, ['KeyW']); for (const mn of G.mines) if (!seen.has(mn)) { seen.add(mn); laid++; times.push(G.time) } }
    const gaps = times.slice(1).map((t, i) => t - times[i]);
    // damage: a dummy drives over an armed mine; a second one stands at the blast radius edge
    ARENA(1, 1, [['rear', 'mines', l]]); G.W.mg = 0; G.mines = [{ x: 1200, y: 680, arm: 0, t: 1 }]; const Rb = 90 + l * 14;
    const a = DUMMY('rust', 1300, 680), b = DUMMY('rust', 1200, 680 + Rb + 17 - 4), c2 = DUMMY('rust', 1200, 680 + Rb + 17 + 10); G.P.x = 300;
    for (let i = 0; i < 20; i++) { a.x = 1300 - i * 10; a.y = 680; HOLD([b, c2], [[1200, 680 + Rb + 13], [1200, 680 + Rb + 27]]); G.P.x = 300; G.P.y = 300; step(1, 1/30, []) }
    out.mines.push({ l, desc: desc('mines', l), laidIn20s: laid, meanGap: +(gaps.reduce((x, y) => x + y, 0) / Math.max(1, gaps.length)).toFixed(2), dmgDirect: Math.round(1e6 - a.hp), dmgAtEdge: Math.round(1e6 - b.hp), dmgOutside: Math.round(1e6 - c2.hp), blastR: Rb });
  }
  // ---- saw: side hits only, damage per hit ----
  out.saw = [];
  for (let l = 1; l <= 4; l++) {
    ARENA(1, 1, [['sides', 'saw', l]]); G.W.mg = 0; const pts = m.sawPoints(G.P, l); const side = DUMMY('rust', pts[0].x, pts[0].y - 17 + 6), front = DUMMY('rust', 1000 + G.P.len / 2 + 30, 680);
    const sp = [[side.x, side.y], [front.x, front.y]];
    for (let i = 0; i < 30; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; G.P.a = 0; HOLD([side, front], sp); step(1, 1/30, []) }
    out.saw.push({ l, desc: desc('saw', l), blades: pts.length, R: pts[0].R, sideDmgPerSec: Math.round(1e6 - side.hp), frontDmg: Math.round(1e6 - front.hp), perHit: D.WSTAT.saw(l)[0] });
  }
  // ---- exhaust: fires while drifting, burn damage ----
  out.exhaust = [];
  for (let l = 0; l <= 3; l++) {
    ARENA(1, 1, l ? [['rear', 'exhaust', l]] : []); G.W.mg = 0; let fires = 0; const seen = new Set();
    G.P.vx = 250; for (let i = 0; i < 150; i++) { step(1, 1/30, ['KeyW', 'KeyD', 'Space']); for (const f of G.fires) if (!seen.has(f)) { seen.add(f); fires++ } }
    ARENA(1, 1, l ? [['rear', 'exhaust', l]] : []); G.W.mg = 0; const e = DUMMY('rust', 1000, 680); G.fires = [{ x: 1000, y: 680, life: 5, max: 5, r: 11 + l * 3, rot: 0 }]; G.P.x = 300; G.P.y = 300;
    for (let i = 0; i < 60; i++) { HOLD([e], [[1000, 680]]); step(1, 1/30, []) }
    out.exhaust.push({ l, desc: desc('exhaust', Math.max(1, l)), firesIn5sDrift: fires, burnDps: +((1e6 - e.hp) / 2).toFixed(1), fireR: 11 + l * 3 });
  }
  // ---- spikes: contact damage per tick ----
  out.spikes = [];
  for (let l = 1; l <= 3; l++) { ARENA(1, 1, [['front', 'spikes', l]]); G.W.mg = 0; const e = DUMMY('rust', 1000 + G.P.r + 17 + 2, 680);
    for (let i = 0; i < 30; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; HOLD([e], [[1000 + G.P.r + 17 + 2, 680]]); step(1, 1/30, []) }
    out.spikes.push({ l, desc: desc('spikes', l), dmgPerSecTouching: Math.round(1e6 - e.hp), expected: Math.round(12 * l / .3) }) }
  // ---- driving parts: top speed after 10 s, 0-200 time, nitro top / refill ----
  out.drive = [];
  for (const [label, parts] of [['none', []], ['v8_1', [['hood', 'v8', 1]]], ['v8_3', [['hood', 'v8', 3]]], ['ballast3', [['trunk', 'ballast', 3]]], ['nitro3', [['trunk', 'nitro', 3]]], ['slicks3', [['sides', 'slicks', 3]]], ['spoiler3', [['rear', 'spoiler', 3]]]]) {
    ARENA(1, 1, parts); G.W.mg = 0; G.P.x = 100; G.P.y = 680; let t200 = null;
    for (let i = 0; i < 300; i++) { G.P.y = 680; G.P.vy = 0; G.P.a = 0; if (G.P.x > 1900) G.P.x = 100; step(1, 1/30, ['KeyW']); if (t200 == null && G.P.sp >= 200) t200 = +((i + 1) / 30).toFixed(2) }
    const top = G.P.sp; G.P.nitro = 1; for (let i = 0; i < 60; i++) { G.P.y = 680; G.P.vy = 0; G.P.a = 0; if (G.P.x > 1900) G.P.x = 100; step(1, 1/30, ['KeyW', 'ShiftLeft']) } const ntop = G.P.sp;
    // nitro refill: 6 s of handbrake drifting in circles
    ARENA(1, 1, parts); G.W.mg = 0; G.P.nitro = 0; G.P.vx = 220; let lat = 0; for (let i = 0; i < 180; i++) { if (Math.hypot(G.P.x - 1000, G.P.y - 680) > 500) { G.P.x = 1000; G.P.y = 680 } step(1, 1/30, ['KeyW', 'KeyD', 'Space']); lat += Math.abs(G.P.lat) } const refill = G.P.nitro;
    // turning: time to turn 180 deg at 150 u/s
    ARENA(1, 1, parts); G.W.mg = 0; G.P.vx = 150; let t180 = null; for (let i = 0; i < 150; i++) { step(1, 1/30, ['KeyD']); if (t180 == null && Math.abs(M.angDiff(G.P.a, 0)) > 3.0) t180 = +((i + 1) / 30).toFixed(2); G.P.vx = Math.cos(G.P.a) * 150; G.P.vy = Math.sin(G.P.a) * 150 }
    out.drive.push({ label, statTop: +G.S.top.toFixed(1), top: +top.toFixed(1), t0to200: t200, nitroTop: +ntop.toFixed(1), nitroRefill6s: +refill.toFixed(3), meanSlip: Math.round(lat / 180), turn180s: t180 });
  }
  // ---- magnet: pickup radius ----
  out.magnet = [];
  for (let l = 0; l <= 3; l++) { ARENA(1, 1, l ? [['rear', 'magnet', l]] : []); G.W.mg = 0; const R = G.S.magnet; G.scraps = [{ x: 1000 + R - 4, y: 680, vx: 0, vy: 0, v: 1, t: 1 }, { x: 1000, y: 680 + R + 8, vx: 0, vy: 0, v: 1, t: 1 }]; const s0 = G.scrap;
    for (let i = 0; i < 60; i++) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; step(1, 1/30, []) } out.magnet.push({ l, R, pickedInside: G.scrap - s0, leftOutside: G.scraps.length }) }
  // ---- toolbox regen; cage/plate/bullbar armour against a 20-dmg bullet ----
  out.toolbox = []; for (let l = 0; l <= 3; l++) { ARENA(1, 1, l ? [['trunk', 'toolbox', l]] : []); G.W.mg = 0; G.P.hp = 10; step(300, 1/30, []); out.toolbox.push({ l, hpPer10s: +(G.P.hp - 10).toFixed(1) }) }
  out.armour = [];
  for (const [label, parts] of [['none', []], ['cage3', [['roof', 'cage', 3]]], ['plate3', [['sides', 'plate', 3]]], ['bullbar3', [['front', 'bullbar', 3]]], ['cage3+plate3+bullbar3', [['roof', 'cage', 3], ['sides', 'plate', 3], ['front', 'bullbar', 3]]]]) {
    ARENA(1, 1, parts); G.W.mg = 0; const hp0 = G.P.hp; G.ebul.push({ x: 1000, y: 680, vx: 0, vy: 0, life: 1, dmg: 20 }); step(1, 1/30, []); out.armour.push({ label, armor: +G.S.armor.toFixed(2), took: +(hp0 - G.P.hp).toFixed(2), maxhp: G.S.maxhp }) }
  // ---- scrapbin: pieces per kill (rust sc 1, brute-free) over 600 kills ----
  out.scrapbin = [];
  for (let l = 0; l <= 3; l++) { ARENA(1, 1, l ? [['trunk', 'scrapbin', l]] : []); let pieces = 0, val = 0; for (let k = 0; k < 600; k++) { G.scraps = []; const e = DUMMY('spit', 1500, 300, 1); if (!e) continue; e.hp = 1; G.ebul = []; G.P.x = 300; G.P.y = 1100; G.bullets.push({ x: 1500, y: 300, vx: 0, vy: 0, life: 1, dmg: 5 }); step(1, 1/30, []); pieces += G.scraps.length; val += G.scraps.reduce((a, s) => a + s.v, 0); G.enemies = [] }
    out.scrapbin.push({ l, luck: G.S.luck, avgPiecesPerSpitKill: +(val / 600).toFixed(3), expected: +(2 * (1 + G.S.luck)).toFixed(2) }) }
  // ---- radar: share of laps that get a pump ----
  out.radar = [];
  for (let l = 0; l <= 3; l++) { ARENA(1, 1, l ? [['roof', 'radar', l]] : []); let n = 0; for (let k = 0; k < 600; k++) { G.wave = 1; m.nextWave(); if (isFinite(G.pumpT)) n++ } G.state = 'pause'; out.radar.push({ l, pumpChance: G.S.pumpChance, measured: +(n / 600).toFixed(3) }) }
  // ---- tank: fuel at lap start and lap length with no pump ----
  out.tank = [];
  for (let l = 0; l <= 3; l++) { const G0 = ARENA(1, 1, l ? [['trunk', 'tank', l]] : []); m.recompute(); m.nextWave(); G.state = 'pause'; G.pumpT = 1e9; G.spawnT = 1e9; G.openers = 0; G.crane.t = 1e9; const f0 = G.fuel; let t = 0; while (G.state !== 'clear' && t < 30 * 120) { step(1, 1/30, []); t++ } out.tank.push({ l, tank: G.tank, fuelAtStart: f0, lapSecIncCountdown: +(t / 30).toFixed(1) }) }
  // ---- skirts: drift multiplier after 3 s of drifting near an enemy ----
  out.skirts = [];
  for (let l = 0; l <= 3; l++) { ARENA(1, 1, l ? [['sides', 'skirts', l]] : []); G.W.mg = 0; const e = DUMMY('rust', 1100, 680); G.P.vx = 230; let peak = 1;
    for (let i = 0; i < 90; i++) { HOLD([e], [[G.P.x + 120, G.P.y]]); step(1, 1/30, ['KeyW', 'KeyD', 'Space']); peak = Math.max(peak, G.drift.mult) } out.skirts.push({ l, driftGain: G.S.driftGain, multAfter3s: +peak.toFixed(2), heat: +G.drift.heat.toFixed(2) }) }
  // ---- tier cards: level fitted and price; level-up from an owned part ----
  ARENA(1, 6, []); out.tiers = [];
  for (const [id, tier, own] of [['v8', 1, 0], ['v8', 2, 0], ['v8', 3, 0], ['v8', 2, 1], ['v8', 3, 1], ['v8', 3, 2], ['mg', 3, 1], ['tesla', 3, 0], ['cage', 2, 3]]) {
    G.build = { turret: { id: 'mg', lvl: id === 'mg' ? own : 1 } }; if (own && id !== 'mg') G.build[D.PART[id].slot] = { id, lvl: own }; m.recompute();
    G.offer = [{ id, tier }]; G.scrap = 1e6; const p = m.price(G.offer[0]), tl = m.targetLvl(G.offer[0]); const ok = m.buy(0);
    const d = D.PART[id]; let exp = 0; for (let l = own + 1; l <= tl; l++) exp += d.cost * (1 + .5 * (l - 1)); exp = Math.round(exp * m.priceScale() * (tl - own > 1 ? .85 : 1));
    out.tiers.push({ id, tier, owned: own, targetLvl: tl, price: p, expected: exp, bought: ok, lvlAfter: G.build[d.slot] && G.build[d.slot].lvl, scrapSpent: 1e6 - G.scrap });
  }
  // replacing a part removes its effect
  ARENA(1, 1, [['hood', 'v8', 3]]); const t3 = G.S.top; G.offer = [{ id: 'rounds', tier: 1 }]; G.scrap = 999; m.buy(0); out.replace = { topWithV8: +t3.toFixed(1), topAfterRounds: +G.S.top.toFixed(1), dmg: G.S.dmg, build: JSON.stringify(G.build) };
  // cage bought mid-run heals the added max hull
  ARENA(1, 1, []); G.P.hp = 50; G.offer = [{ id: 'cage', tier: 1 }]; G.scrap = 999; m.buy(0); out.cageHeal = { hpAfter: G.P.hp, maxhp: G.S.maxhp };
  out.dummyFail = [window.DFAIL || 0, window.DSTATE || ''];
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6parts')
        await g.start(1); await g.ev(SETUP)
        out = await g.ev(TESTS)
        out['errs'] = g.errs
        json.dump(out, open('results_v6_parts.json', 'w'), indent=1)
        for k, v in out.items():
            print(k, json.dumps(v)[:3000])
        await b.close()
asyncio.run(main())
