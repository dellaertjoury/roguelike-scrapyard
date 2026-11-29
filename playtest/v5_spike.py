# v5: where do the long update() frames come from (sim vs lap end -> garage UI), and how deep do cars poke into the wall band.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
RUN = r"""
async ({ laps, car }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause'; const out = { sim: [], shopOpen: [], dead: [], wallPen: 0, wallPenFrames: 0, obsPenMax: 0, penTypes: {} };
  for (let L = 0; L < laps; L++) {
    let f = 0;
    while (G.state !== 'shop' && f++ < 30 * 200) {
      G.keys = {}; if (G.state === 'pause') G.state = 'play'; if (G.startT <= 0 && !G.P.intro) for (const k of BOT.plan('kite')) G.keys[k] = true;
      const s0 = G.state, t0 = performance.now(); m.update(1/30); const dt = performance.now() - t0; if (G.state === 'play') G.state = 'pause';
      (s0 === 'clear' && G.state === 'shop' ? out.shopOpen : s0 === 'play' ? out.sim : out.dead).push(dt);
      G.P.hp = G.S.maxhp;
      for (const e of G.enemies) { const lo = m.EDGE + e.r, pen = Math.max(lo - e.x, e.x - (m.AW - lo), lo - e.y, e.y - (m.AH - lo)); if (pen > .5) { out.wallPenFrames++; out.wallPen = Math.max(out.wallPen, pen); const k = e.type + (e.air ? '-air' : '') + (e.z > 1 ? '-z' : ''); out.penTypes[k] = Math.max(out.penTypes[k] || 0, +pen.toFixed(1)) } }
    }
    G.scrap += 100; BOT.shop(); m.nextWave(); G.state = 'pause';
    await new Promise(r => setTimeout(r, 0));
  }
  const st = a => { a.sort((x, y) => x - y); return { n: a.length, mean: +(a.reduce((x, y) => x + y, 0) / Math.max(1, a.length)).toFixed(2), p99: +(a[Math.floor(a.length * .99)] || 0).toFixed(1), max: +(a[a.length - 1] || 0).toFixed(1) } };
  return { sim: st(out.sim), shopOpen: st(out.shopOpen), other: st(out.dead), wallPenMax: +out.wallPen.toFixed(1), wallPenFrames: out.wallPenFrames, penTypes: out.penTypes };
}
"""
async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5spike')
        await g.ev(BOTJS); await g.start(0)
        res = []
        for car in [0, 0, 2]:
            r = await g.ev(RUN, {'laps': 10, 'car': car}); r['car'] = car; res.append(r); print(json.dumps(r), flush=True)
        r = {'runs': res}
        json.dump({**r, 'errs': g.errs}, open('results_v5_spike.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
