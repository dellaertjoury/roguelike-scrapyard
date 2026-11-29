# v5 smoke: load the pinned build, start each car, run a few seconds, report state + errors.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5smoke')
        info = await g.ev("""() => ({ state: M.G.state, keys: Object.keys(M).sort(), save: localStorage.getItem('ottokeirkhof-run'), cont: !document.getElementById('contPanel').hidden })""")
        print(json.dumps(info))
        for car in range(3):
            r = await g.ev("""(car) => { const m = M, G = m.G; m.start(car); G.state='pause'; step(30*8, 1/30, ['KeyW']);
              return { car, wave: G.wave, top: G.S.top, sp: G.P.sp, x: G.P.x, y: G.P.y, enemies: G.enemies.length, pend: G.pend.length, obs: G.obs.length, ramps: G.ramps.length, oil: G.oil.length, kinds: [...new Set(G.obs.map(o=>o.k))] } }""", car)
            print(json.dumps(r))
        print('ERRS', g.errs)
        await b.close()
asyncio.run(main())
