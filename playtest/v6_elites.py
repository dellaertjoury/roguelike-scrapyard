# v6 elites on laps 5/10/15 with the kiting bot (invulnerable): moves used, damage dealt, stuck, NaN, inside obstacles.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
RUN = r"""
({ car, lap }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause'; G.wave = lap - 1; m.nextWave(); G.state = 'pause';
  const r = { car, lap, elite: null, moves: 0, bladeBites: 0, hooks: 0, hookAirborne: 0, slams: 0, slamOutside: 0, slamInObs: 0, eliteDmg: 0, killedAt: null, nan: false, inObsFrames: 0, stuckSec: 0, maxStuck: 0, lapSec: 0 };
  let E = null, st = 0, prevState = null, t0 = null, f = 0;
  while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) {
    const hp = G.P.hp; BOT.run(1, 'kite');
    if (t0 == null && G.startT <= 0) t0 = G.time;
    if (!E) { E = G.enemies.find(e => e.elite) || null; if (E) r.elite = E.type }
    if (E) {
      if (!isFinite(E.x + E.y)) r.nan = true;
      const s = E.type === 'harvester' ? (E.saw && E.saw.st) : E.type === 'tow' ? (E.hook && E.hook.st) : (E.air ? 'air' : 'ground');
      if (s !== prevState) { if (s === 'wind' || s === 'fly' || s === 'air') r.moves++; if (s === 'hooked') { r.hooks++; if (G.P.z > 5) r.hookAirborne++ } if (s === 'air' && E.slam) { r.slams++; const T = E.slam; if (T.x < m.EDGE + E.r || T.x > m.AW - m.EDGE - E.r || T.y < m.EDGE + E.r || T.y > m.AH - m.EDGE - E.r) r.slamOutside++; if (G.obs.some(o => Math.hypot(o.x - T.x, o.y - T.y) < o.r + E.r)) r.slamInObs++ } }
      if (E.type === 'harvester' && E.saw && E.saw.st === 'hold' && E.saw.d < 299) r.bladeBites += prevState !== 'hold' ? 1 : 0;
      prevState = s;
      if (!E.air && G.obs.some(o => (E.z || 0) < (o.h || 26) && Math.hypot(o.x - E.x, o.y - E.y) < o.r + E.r - 3)) r.inObsFrames++;
      const sp = Math.hypot(E.vx, E.vy); if (sp < 10 && !E.air) { st += 1 / 30; r.stuckSec += 1 / 30; r.maxStuck = Math.max(r.maxStuck, st) } else st = 0;
      if (E.dead && r.killedAt == null) r.killedAt = +(G.time - t0).toFixed(1);
      if (G.P.hp < hp && Math.hypot(E.x - G.P.x, E.y - G.P.y) < 420) r.eliteDmg += hp - G.P.hp;
    }
    G.P.hp = G.S.maxhp;
  }
  r.lapSec = +(G.time - t0).toFixed(1); r.eliteDmg = Math.round(r.eliteDmg); r.stuckSec = +r.stuckSec.toFixed(1); r.maxStuck = +r.maxStuck.toFixed(1);
  return r;
}
"""

EDGE = r"""
() => {
  const m = M, G = m.G, out = {};
  const arena = (lap) => { m.start(1); G.state = 'pause'; G.wave = lap - 1; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.spawnT = 1e9; G.pumpT = 1e9; G.crane.t = 1e9; G.pend = []; G.enemies = []; G.oil = []; G.cones = []; G.fuel = 999; G.openers = 0; G.eliteDue = null; G.S.maxhp = G.P.hp = 1e6 };
  const elite = (type, x, y) => { G.pend.push({ x, y, t: 0, max: 1, type }); step(1, 1/30, []); const e = G.enemies.find(e => e.type === type); return e };
  // tow: hook thrown at an airborne player
  arena(15); G.obs = []; G.ramps = []; let e = elite('tow', 700, 680); G.P.x = 1000; G.P.y = 680; e.cd = 0; e.a = 0;
  let hookedAir = 0, hooks = 0; for (let i = 0; i < 90; i++) { G.P.z = 40; G.P.air = true; G.P.vz = 0; G.P.x = 1000; G.P.y = 680; step(1, 1/30, []); if (e.hook && e.hook.st === 'hooked') hookedAir++ }
  out.towAirborne = { framesHookedWhileAir: hookedAir, hookState: e.hook && e.hook.st };
  // tow: hooked on the ground, then the player jumps (z > 20): still reeled in mid-air?
  arena(15); G.obs = []; G.ramps = []; e = elite('tow', 700, 680); G.P.x = 1000; G.P.y = 680; e.cd = 0; e.a = 0; let k = 0; while (!(e.hook && e.hook.st === 'hooked') && k++ < 120) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; step(1, 1/30, []) }
  const hooked = e.hook.st === 'hooked'; G.P.air = true; G.P.z = 30; G.P.vz = 200; const v0 = Math.hypot(G.P.vx, G.P.vy); step(10, 1/30, []);
  out.towHookedThenAir = { hooked, stateAfter: e.hook.st, pulledSpeedGainInAir: Math.round(Math.hypot(G.P.vx, G.P.vy) - v0) };
  // tow killed while you are hooked: released? hook object left over?
  arena(15); G.obs = []; G.ramps = []; e = elite('tow', 700, 680); G.P.x = 1000; G.P.y = 680; e.cd = 0; k = 0; while (!(e.hook && e.hook.st === 'hooked') && k++ < 120) { G.P.x = 1000; G.P.y = 680; G.P.vx = G.P.vy = 0; step(1, 1/30, []) }
  e.hp = 1; G.bullets.push({ x: e.x, y: e.y, vx: 0, vy: 0, life: 1, dmg: 5 }); step(1, 1/30, []); const vv = []; for (let i = 0; i < 20; i++) { step(1, 1/30, []); vv.push(Math.round(Math.hypot(G.P.vx, G.P.vy))) }
  out.towKilledWhileHooked = { dead: !G.enemies.includes(e), speedsAfter: vv.slice(0, 6) };
  // monster: slam target next to the wall / corner; landing outside or inside things?
  const slams = [];
  for (const [px, py] of [[60, 680], [1960, 680], [1000, 60], [1000, 1320], [60, 60], [1960, 1320]]) {
    arena(10); G.ramps = []; e = elite('monster', 1000, 680); e.cd = 0; G.P.x = px; G.P.y = py; G.P.vx = px < 1000 ? -300 : px > 1000 ? 300 : 0; G.P.vy = py < 680 ? -300 : py > 680 ? 300 : 0;
    let t = null; for (let i = 0; i < 120; i++) { step(1, 1/30, []); if (e.slam && !t) t = { ...e.slam }; if (!e.air && t) break }
    slams.push({ player: [px, py], target: t && [Math.round(t.x), Math.round(t.y)], landed: [Math.round(e.x), Math.round(e.y)], outside: e.x < m.EDGE + e.r - 1 || e.x > m.AW - m.EDGE - e.r + 1 || e.y < m.EDGE + e.r - 1 || e.y > m.AH - m.EDGE - e.r + 1, inObs: G.obs.some(o => Math.hypot(o.x - e.x, o.y - e.y) < o.r + e.r - 2) });
  }
  out.monsterSlams = slams;
  // monster landing on a tyre pile / the tower
  arena(10); G.ramps = []; G.obs = [{ x: 1300, y: 680, r: 40, k: 'tire', v: 0 }]; e = elite('monster', 900, 680); e.cd = 0; G.P.x = 1300; G.P.y = 680; G.P.vx = G.P.vy = 0; let maxPen = 0;
  for (let i = 0; i < 90; i++) { G.P.x = 1300 - 80; G.P.y = 680; step(1, 1/30, []); maxPen = Math.max(maxPen, 40 + e.r - Math.hypot(e.x - 1300, e.y - 680)) }
  out.monsterOnPile = { maxPen: +maxPen.toFixed(1), end: [Math.round(e.x), Math.round(e.y)] };
  // monster killed in the air
  arena(10); G.ramps = []; G.obs = []; e = elite('monster', 1000, 680); e.cd = 0; G.P.x = 1300; G.P.y = 680; k = 0; while (!e.air && k++ < 60) step(1, 1/30, []); step(5, 1/30, []); e.hp = 1; G.bullets.push({ x: e.x, y: e.y, vx: 0, vy: 0, life: 1, dmg: 5 }); const hpB = G.P.hp; step(60, 1/30, []);
  out.monsterKilledAir = { wasAir: k < 60, gone: !G.enemies.includes(e), playerHit: G.P.hp < hpB };
  // harvester blades vs a hay wall between it and you; killed mid-move; leftover after the lap
  arena(5); G.ramps = []; G.obs = [{ x: 1150, y: 680, r: 27, k: 'hay' }]; e = elite('harvester', 900, 680); e.a = 0; e.cd = 0; G.P.x = 1300; G.P.y = 680; let maxD = 0, hits = 0, hp0 = G.P.hp;
  for (let i = 0; i < 90; i++) { G.P.x = 1300; G.P.y = 680; G.P.vx = G.P.vy = 0; e.x = 900; e.y = 680; e.vx = e.vy = 0; e.a = 0; G.P.inv = 0; step(1, 1/30, []); if (e.saw) maxD = Math.max(maxD, e.saw.d) }
  out.harvesterThroughHay = { maxBladeOut: Math.round(maxD), playerDmg: Math.round(hp0 - G.P.hp) };
  arena(5); G.ramps = []; G.obs = []; e = elite('harvester', 900, 680); e.a = 0; e.cd = 0; G.P.x = 1250; G.P.y = 680; k = 0; while (!(e.saw && e.saw.st === 'out') && k++ < 90) { G.P.x = 1250; G.P.y = 680; e.a = 0; step(1, 1/30, []) }
  e.hp = 1; G.bullets.push({ x: e.x, y: e.y, vx: 0, vy: 0, life: 1, dmg: 5 }); const hpH = G.P.hp; step(30, 1/30, []); out.harvesterKilledMidMove = { sawWasOut: k < 90, gone: !G.enemies.includes(e), playerHitAfter: G.P.hp < hpH };
  // leftover: elite alive at lap end, next lap, retry of the same elite lap
  arena(5); e = elite('harvester', 900, 680); G.fuel = .01; step(2, 1/30, []); let n = 0; while (G.state !== 'shop' && n++ < 200) M.update(1/30); M.nextWave(); G.state = 'pause';
  out.leftover = { wave: G.wave, enemies: G.enemies.length, eliteDue: G.eliteDue, banner: G.banner.elite };
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6elites')
        await g.ev(BOTJS); await g.start(0)
        out = []
        for lap in [5, 10, 15]:
            for car in [0, 1, 2]:
                for k in range(2):
                    r = await g.ev(RUN, {'car': car, 'lap': lap}); out.append(r); print(json.dumps(r), flush=True)
        edge = await g.ev(EDGE); print('EDGE', json.dumps(edge), flush=True)
        json.dump({'runs': out, 'edge': edge, 'errs': g.errs}, open('results_v6_elites.json', 'w'), indent=1)
        print('ERRS', g.errs)
        await b.close()
asyncio.run(main())
