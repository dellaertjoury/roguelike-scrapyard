# v5: saved-run edge cases that need a fresh browser: localStorage throwing / missing, odd saves clicked via JS.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL, ARGS, THREE
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
TOSHOP = r"""(n) => { const G = M.G; let f = 0; while (f++ < n) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) }
  G.state = 'play'; G.fuel = .001; let k = 0; while (G.state !== 'shop' && k++ < 400) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) } return G.state }"""
OUT = {}
async def main():
    async with async_playwright() as pw:
        for mode in ['setThrows', 'noStorage']:
            b2 = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
            pg = await b2.new_page(viewport={'width': 1366, 'height': 768})
            errs = []
            pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text and 'Failed to load' not in m.text and 'GPU stall' not in m.text else None)
            await pg.route('**/three.module.js', lambda r: r.fulfill(path=THREE, content_type='application/javascript'))
            await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
            if mode == 'setThrows':
                await pg.add_init_script("Storage.prototype.setItem = function () { throw new DOMException('quota', 'QuotaExceededError') }")
            else:
                await pg.add_init_script("Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new DOMException('denied', 'SecurityError') } })")
            await pg.goto(os.environ.get('GAME_URL'))
            res = {'mode': mode}
            try:
                await pg.wait_for_selector('#loading', state='detached', timeout=30000)
                await pg.evaluate(INSTALL); await pg.evaluate(BOTJS)
                await pg.click('.car[data-i="0"]'); await pg.wait_for_timeout(300)
                await pg.evaluate("M.G.state='pause'")
                res['toShop'] = await pg.evaluate(TOSHOP, 60)
                res['buy'] = await pg.evaluate("() => { M.G.scrap = 100; return M.buy(0) }")
                await pg.evaluate("() => { M.reroll(); M.toggleLock(0) }")
                await pg.click('#go'); await pg.wait_for_timeout(200)
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
                await pg.click('#pMenu'); await pg.wait_for_timeout(300)
                res['menu'] = await pg.evaluate("() => ({ state: M.G.state, panel: !document.getElementById('contPanel').hidden })")
                await pg.click('.car[data-i="1"]'); await pg.wait_for_timeout(300)
                res['restart'] = await pg.evaluate("() => M.G.state")
                await pg.evaluate("M.G.state='pause'")
                res['toShop2'] = await pg.evaluate(TOSHOP, 30)
                res['dieOk'] = await pg.evaluate("() => { const G = M.G; M.nextWave(); G.startT = 0; G.P.intro = false; G.P.inv = 0; G.ebul.push({ x: G.P.x, y: G.P.y, vx: 0, vy: 0, life: 1, dmg: 9999 }); step(3); let k = 0; while (G.state !== 'over' && k++ < 200) M.update(1/30); return G.state }")
                await pg.wait_for_timeout(300)
                res['overShown'] = await pg.evaluate("() => !document.getElementById('over').classList.contains('hide')")
            except Exception as e:
                res['exc'] = str(e)[:300]
            res['errors'] = errs[:10]
            OUT[mode] = res; print('NOSTORAGE', json.dumps(res))
            await b2.close()
        # odd saves that timed out on the playwright click: use a JS click
        b, g = await open_game(pw, 'v5save2')
        await g.ev(BOTJS)
        await g.ev("() => { M.start(1); M.G.state = 'pause' }")
        await g.ev(TOSHOP, 60)
        good = json.loads(await g.ev("localStorage.getItem('ottokeirkhof-run')"))
        cases = {'side5': dict(good, side=5), 'sideNeg': dict(good, side=-1), 'rerollMissing': {k: v for k, v in good.items() if k != 'rerollCost'},
                 'towerOutside': dict(good, towerPos={'x': -500, 'y': 5000}), 'rerollNeg': dict(good, rerollCost=-5, scrap=10), 'waveString': dict(good, wave='5'), 'offerString': dict(good, offer='abc')}
        for name, sv in cases.items():
            await g.ev("(v) => localStorage.setItem('ottokeirkhof-run', v)", json.dumps(sv))
            n0 = len(g.errs)
            await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached', timeout=60000); await g.ev(INSTALL); await g.ev(BOTJS)
            r = await g.ev(r"""() => { document.getElementById('contGo') && document.getElementById('contGo').click(); const G = M.G;
                const s = { state: G.state, wave: G.wave, rerollCost: G.rerollCost, typeofReroll: typeof G.rerollCost, scrap: G.scrap, crA: G.crane && G.crane.a, tower: G.towerPos, menuVisible: !document.getElementById('menu').classList.contains('hide') };
                if (G.state === 'shop') {
                  if (s.rerollCost < 0) { const a = G.scrap; M.reroll(); M.reroll(); M.reroll(); s.rerollThrice = G.scrap - a }
                  M.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.wave >= 2 && (G.crane.t = .01);
                  let nanBall = false; step(30 * 8, 1/30, ['KeyW', 'KeyD'], () => { const C = G.crane; if (C.st === 'swing' && !isFinite(C.a)) nanBall = true });
                  Object.assign(s, { after: G.state, crane: G.crane.st, craneA: G.crane.a, nanBall, x: G.P.x, y: G.P.y, wave2: G.wave, rerollAfterLap: G.rerollCost });
                  const ui = window.SC; try { SC.render(1/30) } catch (e) { s.renderErr = String(e) }
                }
                return s }""")
            r['errors'] = g.errs[n0:][:4]
            OUT['odd_' + name] = r; print('ODD', name, json.dumps(r))
            await g.ev("() => { M.clearRun(); }")
        # second-click-abort state persists? click abort once, wait, click elsewhere, abort again later = 1 click
        await g.ev(TOSHOP, 0) if False else None
        await b.close()
        json.dump(OUT, open('results_v5_save2.json', 'w'), indent=1)
asyncio.run(main())
