# v6: resumeRun() failing inside its try/catch (G.on.shop throws once): what does the player see?
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
SAVE = '{"v":1,"t":1764600000000,"car":1,"wave":3,"retry":false,"scrap":40,"score":900,"wrecks":9,"bestDrift":0,"build":{"turret":{"id":"mg","lvl":1}},"offer":[{"id":"v8","tier":1}],"rerollCost":5,"hp":60,"nitro":0.5,"towerPos":null,"side":0}'
async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6resumefail')
        await g.ev(f"localStorage.setItem('ottokeirkhof-run', {json.dumps(SAVE)})")
        await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached'); await g.ev(INSTALL)
        await g.ev("() => { const o = M.G.on.shop; M.G.on.shop = () => { M.G.on.shop = o; throw new Error('boom (test)') } }")
        await g.page.click('#contGo'); await g.page.wait_for_timeout(800)
        st = await g.ev("() => ({ state: M.G.state, save: !!localStorage.getItem('ottokeirkhof-run'), contVisible: !document.getElementById('contPanel').hidden, menuVisible: !document.getElementById('menu').classList.contains('hide'), shopVisible: !document.getElementById('shop').classList.contains('hide'), P: !!M.G.P, carsLocked: document.getElementById('menu').classList.contains('hasSave') })")
        await g.shot('v6_resume_fail.png')
        await g.page.click('#contGo'); await g.page.wait_for_timeout(500)
        st2 = await g.ev("() => ({ state: M.G.state, contVisible: !document.getElementById('contPanel').hidden })")
        await g.page.click('.car[data-i="0"]'); await g.page.wait_for_timeout(500)
        st3 = await g.ev("() => ({ state: M.G.state, car: M.G.car && M.G.car.id, wave: M.G.wave })")
        out = {'afterFail': st, 'secondContinueClick': st2, 'carClick': st3, 'errs': g.errs}
        print(json.dumps(out, indent=1)); json.dump(out, open('results_v6_resumefail.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
