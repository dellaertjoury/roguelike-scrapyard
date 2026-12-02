# v6 economy: kiting/shooting bot that buys parts, laps 1-12, per car. Mortal (real deaths) or god (income curve).
# Per lap: lap length, scrap by source, wrecks, parts bought, tier odds seen, thief losses, pump laps, pump blasts.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()

RUN = r"""
({ car, laps, mode, god }) => {
  const m = M, G = m.G, out = { car: m.G && D.CARS[car].id, mode, god, laps: [] };
  m.start(car); G.state = 'pause';
  for (let L = 1; L <= laps; L++) {
    const rec = { lap: G.wave, t0: G.time, scrap0: G.scrap, wreck0: G.wrecks, score0: G.score, stunt: 0, pickup: 0, bank: 0, lostGround: 0, pump: isFinite(G.pumpT), pumpGot: 0, pumpBlast: false, stolen: 0, spawned: 0, hp0: Math.round(G.P.hp), dmgTaken: 0, enemiesPeak: 0 };
    const steal = new Map(), seen = new Set(); let lastD = G.driftScrap, frames = 0, lastScraps = [], lastP = null;
    while (G.state !== 'shop' && G.state !== 'over' && frames < 30 * 400) {
      const hpB = G.P.hp, scB = G.scrap, stB = G.state, dsB = G.driftScrap;
      lastScraps = G.scraps.map(s => ({ x: s.x, y: s.y, v: s.v })); lastP = { x: G.P.x, y: G.P.y };
      BOT.run(1, mode); frames++;
      if (G.P.hp < hpB) rec.dmgTaken += hpB - G.P.hp;
      const dScrap = G.scrap - scB, dStunt = G.driftScrap - dsB;
      if (stB !== 'clear' && G.state === 'clear') { // lap just ended: what was banked from the ground, what was lost
        const R = G.S.magnet * 2; for (const s of lastScraps) { if (Math.hypot(s.x - lastP.x, s.y - lastP.y) < R) rec.bank += s.v * m.SCRAP_VAL; else rec.lostGround += s.v * m.SCRAP_VAL }
      } else if (dScrap > 0) { rec.stunt += dStunt; rec.pickup += dScrap - dStunt }
      if (god && (G.state === 'play' || G.state === 'pause' || G.state === 'dead')) { G.P.hp = G.S.maxhp; if (G.state === 'dead') G.state = 'pause' }
      for (const e of G.enemies) { if (!seen.has(e)) { seen.add(e); rec.spawned++ } if (e.type === 'thief') steal.set(e, (e.stolen || 0) + (e.siph || 0)) }
      rec.enemiesPeak = Math.max(rec.enemiesPeak, G.enemies.length);
      if (G.pump && G.pump.broken) rec.pumpBlast = true;
    }
    rec.stunt = G.driftScrap; // per-lap stunt scrap
    rec.lapSec = +(G.time - rec.t0 - 3 - (G.state === 'shop' ? 2.8 : 1.6)).toFixed(1);
    rec.stolen = +[...steal.values()].reduce((a, b) => a + b, 0).toFixed(1); rec.stolenG = +(G.stolen || 0).toFixed(1); rec.logLines = (G.log || []).filter(r => r.lap === rec.lap).length;
    rec.pumpGot = G.pump ? +G.pump.got.toFixed(1) : 0;
    rec.income = G.scrap - rec.scrap0; rec.wrecks = G.wrecks - rec.wreck0; rec.hpEnd = Math.round(G.P.hp); rec.maxhp = G.S.maxhp; rec.dmgTaken = Math.round(rec.dmgTaken);
    rec.died = G.state === 'over'; rec.score = G.score;
    if (G.state === 'shop') {
      rec.tiers = G.offer.map(it => it.tier || 1); rec.offerPrices = G.offer.map(it => it.id + ':' + m.price(it));
      rec.medianPrice = G.offer.map(it => m.price(it)).sort((a, b) => a - b)[2];
      rec.bought = BOT.shop(); rec.scrapLeft = G.scrap;
    } else rec.bought = [];
    delete rec.t0; delete rec.scrap0; delete rec.wreck0; delete rec.score0;
    out.laps.push(rec);
    if (G.state !== 'shop') break;
    m.nextWave(); G.state = 'pause';
  }
  out.build = Object.entries(G.build).map(([k, v]) => k + ':' + v.id + v.lvl).join(' ');
  out.score = G.score; out.reached = G.wave; out.died = G.state === 'over';
  return out;
}
"""

# farming: replay lap N with quitLap after t seconds, many times; compare scrap/min and prices with progressing
FARM = r"""
({ car, lap, quitAfter, cycles }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause'; G.wave = lap - 1; m.nextWave(); G.state = 'pause';
  const s0 = G.scrap, t0 = G.time; let hp0 = G.P.hp;
  for (let c = 0; c < cycles; c++) {
    let f = 0; while (G.state !== 'shop' && G.state !== 'over' && f++ < 30 * (quitAfter + 3)) { BOT.run(1, 'kite') }
    if (G.state === 'over') return { car, lap, died: true, cycle: c };
    if (G.state !== 'shop') { G.state = 'play'; m.quitLap(); while (G.state !== 'shop') m.update(1/30) }
    if (G.P.hp < G.S.maxhp * .5) m.repair();
    m.nextWave(); G.state = 'pause';
  }
  const mins = (G.time - t0) / 60;
  return { car, lap, quitAfter, cycles, wave: G.wave, scrap: G.scrap - s0, scrapPerMin: Math.round((G.scrap - s0) / mins), repairCost: m.repairCost(), priceScale: +m.priceScale().toFixed(2), hp: Math.round(G.P.hp) };
}
"""

async def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    modes = sys.argv[2].split(',') if len(sys.argv) > 2 else ['kite', 'kite+god']
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6econ')
        await g.ev(BOTJS); await g.start(0)
        res = []
        for mode in modes:
            for car in [0, 1, 2]:
                for k in range(runs):
                    r = await g.ev(RUN, {'car': car, 'laps': int(os.environ.get('LAPS', 12)), 'mode': mode.split('+')[0], 'god': mode.endswith('+god')})
                    res.append(r)
                    print(mode, car, 'reached', r['reached'], 'died', r['died'], 'score', r['score'], r['build'], flush=True)
                    for l in r['laps']:
                        print('  ', json.dumps({k: l.get(k) for k in ['lap', 'lapSec', 'income', 'pickup', 'stunt', 'bank', 'lostGround', 'wrecks', 'spawned', 'pump', 'pumpGot', 'pumpBlast', 'stolen', 'stolenG', 'logLines', 'hp0', 'hpEnd', 'maxhp', 'dmgTaken', 'died', 'tiers', 'medianPrice', 'bought']}), flush=True)
        farm = []
        if True:
            for car in [2]:
                for lap, qa in [(3, 20), (6, 10)]:
                    r = await g.ev(FARM, {'car': car, 'lap': lap, 'quitAfter': qa, 'cycles': 6}); farm.append(r); print('FARM', json.dumps(r), flush=True)
        json.dump({'runs': res, 'farm': farm, 'errs': g.errs}, open('results_v6_econ_' + '_'.join(m.replace('+', '') for m in modes) + '.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
