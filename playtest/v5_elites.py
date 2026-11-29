# v5 elites on laps 5/10/15 with the kiting bot (invulnerable): moves used, damage dealt, stuck, NaN, inside obstacles.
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
async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5elites')
        await g.ev(BOTJS); await g.start(0)
        out = []
        for lap in [5, 10, 15]:
            for car in [0, 1, 2]:
                for k in range(2):
                    r = await g.ev(RUN, {'car': car, 'lap': lap}); out.append(r); print(json.dumps(r), flush=True)
        json.dump({'runs': out, 'errs': g.errs}, open('results_v5_elites.json', 'w'), indent=1)
        print('ERRS', g.errs)
        await b.close()
asyncio.run(main())
