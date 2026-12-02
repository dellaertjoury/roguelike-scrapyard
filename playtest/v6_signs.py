# v6 signs: lap banner, elite banner, crane warning (nearly opaque, pulsing .8-1), out-of-fuel sign, with the history
# panel present, at 1366x768 / 1280x720 / 390x844. Captures computed opacity, padding and overlaps.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_ui.py')).read()
RECTS = src.split('RECTS = r"""')[1].split('"""')[0]
SEL = ['#log', '#banner', '#craneSign', '#hullPlate', '#scrapPlate', '#cluster', '#driftMtr', '#bossPnl']
INFO = r"""() => { const cs = document.getElementById('craneSign'), b = document.getElementById('banner'), g = getComputedStyle(cs), gb = getComputedStyle(b);
  return { crane: { on: cs.classList.contains('on'), opacity: g.opacity, anim: g.animationName, bg: g.backgroundImage.slice(0, 80), pad: g.padding, text: cs.innerText.replace(/\n/g, ' | ') },
    banner: { cls: b.className, opacity: gb.opacity, pad: gb.padding, title: b.querySelector('b').textContent, titleFs: getComputedStyle(b.querySelector('b')).fontSize, w: Math.round(b.getBoundingClientRect().width), sub: b.querySelector('span').textContent } } }"""

async def run(pw, vw, vh, touch, res):
    tag = f'{vw}x{vh}'
    b, g = await open_game(pw, 'v6signs_' + tag, vw=vw, vh=vh, touch=touch)
    await g.start(1)
    r = {}
    # crane warning in play
    await g.ev("() => { const G = M.G; G.wave = 3; M.nextWave(); G.startT = 0; G.P.intro = false; G.P.x = 900; G.P.y = 700; for (let i = 0; i < 4; i++) M.logMsg('Regel ' + (i + 1) + ': Schroot opgeraapt: +' + (i * 7)); G.crane.st = 'warn'; G.crane.t = 60; G.P.hp = 1e5; G.spawnT = 1e9; G.crane.from = 0; G.crane.to = 1; G.crane.R = 1000; G.state = 'play' }")
    await g.page.wait_for_timeout(900)
    r['crane'] = await g.ev(INFO); r['crane_rects'] = await g.ev(RECTS, SEL); await g.shot(f'v6_sign_crane_{tag}.png')
    ops = []
    for i in range(8):
        ops.append(await g.ev("getComputedStyle(document.getElementById('craneSign')).opacity")); await g.page.wait_for_timeout(120)
    r['craneOpacitySamples'] = ops
    await g.ev("M.G.state = 'pause'")
    # elite lap banner (lap 5) right at the start
    await g.ev("() => { const G = M.G; G.wave = 4; M.nextWave(); G.state = 'play' }"); await g.page.wait_for_timeout(500)
    await g.ev("M.G.state = 'pause'"); r['elite'] = await g.ev(INFO); r['elite_rects'] = await g.ev(RECTS, SEL); await g.shot(f'v6_sign_elite_{tag}.png')
    # out of fuel
    await g.ev("() => { const G = M.G; G.startT = 0; G.P.intro = false; G.fuel = .001; G.state = 'play' }"); await g.page.wait_for_timeout(500)
    await g.ev("() => { if (M.G.state === 'play') M.G.state = 'pause' }"); r['fuel'] = await g.ev(INFO); await g.shot(f'v6_sign_fuel_{tag}.png')
    r['errs'] = g.errs
    res[tag] = r
    await b.close()

async def main():
    res = {}
    async with async_playwright() as pw:
        for vw, vh, t in [(1366, 768, False), (1280, 720, False), (390, 844, True)]:
            await run(pw, vw, vh, t, res)
            print(vw, vh, json.dumps(res[f'{vw}x{vh}'])[:2500], flush=True)
    json.dump(res, open('results_v6_signs.json', 'w'), indent=1)
asyncio.run(main())
