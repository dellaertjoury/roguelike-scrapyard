# v6 pumps in real laps: who dents/blows up the pump (player vs enemies), fuel actually pumped, blast damage taken.
# Two bot styles: 'post' (v4 bot: drives at the pump itself) and 'pad' (parks on the pad 80 u from the post).
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()

RUN = r"""
({ car, laps, style }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause'; const out = [];
  // pad-aware plan: aim for a spot on the pad 80 u from the post, on our side, then brake and hold
  const plan0 = BOT.plan;
  const plan = mode => { const P = G.P, pu = G.pump;
    if (style === 'pad' && pu && !pu.empty && G.fuel < G.tank - 3) { const a = Math.atan2(P.y - pu.y, P.x - pu.x), tx = pu.x + Math.cos(a) * 80, ty = pu.y + Math.sin(a) * 80; const d = Math.hypot(tx - P.x, ty - P.y);
      if (d < 60) return P.sp > 30 ? ['KeyS'] : []; return BOT.steerTo(tx, ty, {}) }
    return plan0(mode) };
  for (let L = 1; L <= laps; L++) {
    const rec = { impacts: [], lap: G.wave, pump: false, opened: false, playerHits: 0, enemyHits: 0, playerDent: 0, enemyDent: 0, brokenBy: null, fuel: 0, blastDmg: 0, t: 0, byType: {} };
    G.pumpT = 3; // force a pump every lap for the measurement
    let f = 0;
    while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * 200) {
      const pu = G.pump, hp0 = pu && pu.hp, wasBroken = pu && pu.broken, pHp = G.P.hp;
      G.keys = {}; if (G.state === 'pause') G.state = 'play';
      if (G.startT <= 0 && !G.P.intro) for (const k of plan('kite')) G.keys[k] = true;
      m.update(1/30); if (G.state === 'play') G.state = 'pause';
      if (G.pump) { rec.opened = true;
        if (pu === G.pump && hp0 != null && G.pump.hp < hp0 - 1e-6) { // who touched the post this frame?
          const cands = [G.P, ...G.enemies].map(o => ({ o, d: Math.hypot(o.x - pu.x, o.y - pu.y) - (o.r || 0) })).sort((a, b) => a.d - b.d); const who = cands[0].o;
          const dmg = hp0 - G.pump.hp; if (who === G.P) { rec.playerHits++; rec.playerDent += dmg; rec.impacts.push(Math.round(dmg / .45 + 110)) } else { rec.enemyHits++; rec.enemyDent += dmg; rec.byType[who.type] = (rec.byType[who.type] || 0) + 1 }
          if (G.pump.broken && !wasBroken) { rec.brokenBy = who === G.P ? 'player' : who.type; rec.t = +(G.time).toFixed(1); rec.blastDmg = Math.max(0, pHp - G.P.hp) }
        }
        rec.fuel = +G.pump.got.toFixed(1);
      }
      G.P.hp = G.S.maxhp;
    }
    rec.playerDent = Math.round(rec.playerDent); rec.enemyDent = Math.round(rec.enemyDent); rec.blastDmg = Math.round(rec.blastDmg);
    out.push(rec);
    if (G.state !== 'shop') break; m.nextWave(); G.state = 'pause';
  }
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6pump')
        await g.ev(BOTJS); await g.start(0)
        res = {}
        for style in ['post', 'pad']:
            res[style] = []
            for car in [0, 1, 2]:
                for k in range(2):
                    r = await g.ev(RUN, {'car': car, 'laps': 10, 'style': style}); res[style] += r
                    for l in r: print(style, car, json.dumps(l), flush=True)
        for style in res:
            L = [l for l in res[style] if l['opened']]
            n = len(L); br = [l for l in L if l['brokenBy']]
            print('SUMMARY', style, 'laps', n, 'broken', len(br), 'byPlayer', sum(1 for l in br if l['brokenBy'] == 'player'), 'byEnemy', sum(1 for l in br if l['brokenBy'] != 'player'),
                  'meanFuel', round(sum(l['fuel'] for l in L) / max(1, n), 1), 'enemyHitsPerLap', round(sum(l['enemyHits'] for l in L) / max(1, n), 2), 'playerHitsPerLap', round(sum(l['playerHits'] for l in L) / max(1, n), 2),
                  'blastDmgMean', round(sum(l['blastDmg'] for l in br) / max(1, len(br)), 1))
        json.dump({'res': res, 'errs': g.errs}, open('results_v6_pump.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
