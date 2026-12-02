# v6: continue-panel abort button: arms on click, disarms after 3 s, aborts on a second click within 3 s.
# Timed inside the page (performance.now): Playwright waits stretch a lot under swiftshader.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
SAVE = '{"v":1,"t":1764600000000,"car":1,"wave":3,"retry":false,"scrap":40,"score":900,"wrecks":9,"bestDrift":0,"build":{"turret":{"id":"mg","lvl":1}},"offer":[{"id":"v8","tier":1}],"rerollCost":5,"hp":60,"nitro":0.5,"towerPos":null,"side":0}'
JS = r"""async () => {
  const sl = ms => new Promise(r => setTimeout(r, ms)), ab = () => document.getElementById('contAbort');
  const st = () => ({ t: Math.round(performance.now() - t0), sure: ab().classList.contains('sure'), txt: ab().textContent, save: !!localStorage.getItem('ottokeirkhof-run'), panelHidden: document.getElementById('contPanel').hidden });
  const out = []; const t0 = performance.now();
  ab().click(); out.push(['click1', st()]);
  await sl(2500); out.push(['2.5s', st()]);
  await sl(800); out.push(['3.3s', st()]);
  ab().click(); out.push(['click2', st()]);
  await sl(1500); out.push(['1.5s later', st()]);
  ab().click(); out.push(['click3', st()]);
  return out }"""
async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6abort')
        await g.ev(f"localStorage.setItem('ottokeirkhof-run', {json.dumps(SAVE)})")
        await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached'); await g.ev(INSTALL)
        out = {'seq': await g.ev(JS)}
        await g.page.click('.car[data-i="2"]'); await g.page.wait_for_timeout(400)
        out['carClick'] = await g.ev("() => ({ state: M.G.state, car: M.G.car && M.G.car.id })")
        out['errs'] = g.errs
        print(json.dumps(out, indent=0)); json.dump(out, open('results_v6_abort.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
