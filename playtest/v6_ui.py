# v6 UI (adds #log history, signs, phone garage scroll/footer, card tooltips): menu with save panel (and abort confirm), lap start, busy HUD (lap 8, oil, pump, crane), pause, garage
# (tier cards, locked, sold, 3D preview), game over at 1920x1080, 1366x768, 1280x720, 390x844 (touch).
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_ui.py')).read()
RECTS = src.split('RECTS = r"""')[1].split('"""')[0].replace("'#hud *, #shop *, #pause *, #settings *, #over *'", "'#hud *, #shop *, #pause *, #settings *, #over *, #menu *'")
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
SIZES = [(1920, 1080, False), (1366, 768, False), (1280, 720, False), (390, 844, True)]
HUDSEL = ['#log', '#hullPlate', '#scrapPlate', '#cluster', '#driftMtr', '#bossPnl', '#banner', '#count', '#craneSign', '#touch', '#tPause']
MENUSEL = ['#title', '#bestLine', '#contPanel', '#cars', '#packs', '#mSettings', '#contGo', '#contAbort']
TOSHOP = r"""(n) => { const G = M.G; let f = 0; while (f++ < n) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) }
  G.state = 'play'; G.fuel = .001; let k = 0; while (G.state !== 'shop' && k++ < 400) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) } return G.state }"""

async def run_size(pw, vw, vh, touch, res):
    tag = f'{vw}x{vh}'
    b, g = await open_game(pw, 'v6ui_' + tag, vw=vw, vh=vh, touch=touch)
    await g.ev("(async () => { window.UI = await import('/src/ui.js') })()"); await g.ev(BOTJS)
    r = {}
    await g.ev("localStorage.removeItem('ottokeirkhof-run')")
    await g.shot(f'v6_menu_{tag}.png'); r['menu'] = await g.ev(RECTS, MENUSEL)
    # make a save: hearse to the lap-3 garage, with a long scrap number
    await g.page.click('.car[data-i="2"]'); await g.page.wait_for_timeout(300); await g.ev("M.G.state='pause'")
    await g.ev(TOSHOP, 30); await g.ev("() => { M.G.scrap = 12345; M.G.wrecks = 678; M.G.wave = 12; M.saveRun() }")
    await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached', timeout=60000); await g.ev(INSTALL); await g.ev(BOTJS)
    await g.ev("(async () => { window.UI = await import('/src/ui.js') })()")
    await g.page.wait_for_timeout(300)
    await g.shot(f'v6_menu_save_{tag}.png'); r['menu_save'] = await g.ev(RECTS, MENUSEL)
    await g.ev("document.getElementById('contAbort').click()"); await g.page.wait_for_timeout(200)
    await g.shot(f'v6_menu_abort_{tag}.png'); r['menu_abort'] = await g.ev(RECTS, MENUSEL)
    await g.ev("document.getElementById('contGo').click()"); await g.page.wait_for_timeout(600)
    # garage with tier cards, a locked and a sold card
    await g.ev("""() => { const m = M, G = m.G; G.offer[0].tier = 3; G.offer[1].tier = 2; G.offer[1].locked = true; G.scrap = 99999; m.buy(2); G.scrap = 40; G.P.hp = G.S.maxhp * .4;
      Object.assign(G.build, { roof: { id: 'radar', lvl: 3 }, hood: { id: 'cooler', lvl: 2 }, sides: { id: 'skirts', lvl: 3 }, trunk: { id: 'toolbox', lvl: 2 }, turret2: { id: 'mg2', lvl: 2 } }); m.recompute(); UI.renderShop() }""")
    await g.page.wait_for_timeout(700)
    await g.shot(f'v6_garage_{tag}.png'); r['garage'] = await g.ev(RECTS, ['#cards', '#blueprint', '#build', '#reroll', '#repair', '#go', '#shopScrap', '#lockHint', '#bpCanvas'])
    r['garage_cards'] = await g.ev("""() => [...document.querySelectorAll('#cards .card')].map(c => { const nm = c.querySelector('.nm'), d = c.querySelector('.d'), r = c.getBoundingClientRect(); return { cls: c.className, nmClip: nm.scrollWidth > nm.clientWidth + 1, dClip: d.scrollHeight > d.clientHeight + 1, off: r.right > innerWidth + 1 || r.bottom > innerHeight + 1, h: r.height | 0 } })""")
    # hover a card to preview it on the 3D car
    try:
        await g.page.hover('#cards .card[data-i="0"]', timeout=3000); await g.page.wait_for_timeout(400); await g.shot(f'v6_garage_hover_{tag}.png')
    except Exception as e:
        r['hoverErr'] = str(e)[:100]
    # phone garage: scroll column, fixed footer, tooltips
    r['garage_scroll'] = await g.ev("""() => { const sh = document.getElementById('shop'), f = document.querySelector('#shop .gfoot'), fr = f && f.getBoundingClientRect();
      const cards = [...document.querySelectorAll('#cards .card')]; const titles = cards.map(c => c.getAttribute('title') || '');
      const out = { scrollH: sh.scrollHeight, clientH: sh.clientHeight, footPos: f && getComputedStyle(f).position, footTop: fr && Math.round(fr.top), footBottom: fr && Math.round(fr.bottom), titlesOk: titles.every(t => t.includes(':')), title0: titles[0], chipTitles: [...document.querySelectorAll('.slotgrid .chip')].map(c => c.getAttribute('title')).slice(0, 3) };
      sh.scrollTop = sh.scrollHeight; const last = cards.length ? cards[cards.length - 1].getBoundingClientRect() : null; const bs = document.getElementById('build').getBoundingClientRect();
      out.afterScroll = { scrollTop: sh.scrollTop, buildBottom: Math.round(bs.bottom), footTop: Math.round(f.getBoundingClientRect().top), buildHiddenUnderFoot: bs.bottom > f.getBoundingClientRect().top + 2 };
      return out }""")
    await g.shot(f'v6_garage_scrolled_{tag}.png')
    await g.ev("document.getElementById('shop').scrollTop = 0")
    await g.ev("document.getElementById('go').click()"); await g.page.wait_for_timeout(200)
    await g.ev("() => { M.G.state = 'pause'; for (const s of ['Slieren 1.234 · +3 schroot', 'Pompe open', 'Schroot opgeraapt: +42', 'SLOOPHAMER!', 'Toertje 12 gedaan: +312 schroot met e hele lange zin derachter om te zien of da past']) M.logMsg(s, '#ffc23d') }")
    await g.ev("M.G.state = 'play'"); await g.page.wait_for_timeout(500); await g.ev("M.G.state = 'pause'")
    await g.shot(f'v6_lapstart_{tag}.png'); r['lapstart'] = await g.ev(RECTS, HUDSEL)
    # lap 8, busy: pump, oil, crane warning, many cars
    await g.ev("""() => { const m = M, G = m.G; G.state = 'pause'; G.wave = 7; m.nextWave(); G.state = 'pause'; step(100, 1/30, ['KeyW']); G.startT = 0; G.P.intro = false; G.P.x = 900; G.P.y = 650;
      G.pump = { x: 1100, y: 560, res: 18, got: 12, empty: false, hp: 40, id: 3 }; G.oil.push({ x: 820, y: 760, r: 60, a: 0, seed: 3 });
      const ty = ['rust', 'spit', 'thief']; for (let i = 0; i < 24; i++) G.pend.push({ x: 600 + (i % 6) * 120, y: 400 + Math.floor(i / 6) * 120, t: 0, max: 1, type: ty[i % 3] }); step(1, 1/30, []);
      for (const e of G.enemies) { e.hp = e.max = 1e9 } G.crane.st = 'warn'; G.crane.t = 2.8; G.crane.from = 0; G.crane.to = 1; G.crane.R = 1100;
      G.drift.on = true; G.drift.pts = 12345; G.drift.mult = 3.4; G.drift.time = 3; G.drift.heat = .8; G.scrap = 12345; G.wrecks = 321; G.fuel = 7.5; G.P.nitro = .5 }""")
    await g.ev("M.G.state = 'play'"); await g.page.wait_for_timeout(700); await g.ev("M.G.state = 'pause'")
    await g.shot(f'v6_hud_busy_{tag}.png'); r['hud_busy'] = await g.ev(RECTS, HUDSEL)
    await g.ev("UI.show('pause')"); await g.page.wait_for_timeout(300); await g.shot(f'v6_pause_{tag}.png'); r['pause'] = await g.ev(RECTS, ['#pause .box', '#pause', '#pGarage', '#pMenu', '#resume'])
    await g.ev("UI.show(null)")
    # game over
    await g.ev("() => { const m = M, G = m.G; G.state = 'pause'; G.P.hp = 1; G.P.inv = 0; G.ebul.push({ x: G.P.x, y: G.P.y, vx: 0, vy: 0, life: 1, dmg: 999 }); G.state = 'play'; m.update(1/30); for (let i = 0; i < 80 && G.state !== 'over'; i++) m.update(1/30) }")
    await g.page.wait_for_timeout(600); await g.shot(f'v6_over_{tag}.png'); r['over'] = await g.ev(RECTS, ['#over', '#again'])
    r['errs'] = g.errs
    res[tag] = r
    await b.close()

async def main():
    res = {}
    async with async_playwright() as pw:
        for vw, vh, touch in SIZES:
            await run_size(pw, vw, vh, touch, res)
            rr = res[f'{vw}x{vh}']
            print(f'== {vw}x{vh}', flush=True)
            for k, v in rr.items():
                if isinstance(v, dict) and ('overlaps' in v or 'clipped' in v):
                    print(' ', k, 'OV', v.get('overlaps'), 'CLIP', v.get('clipped'), 'OFF', [s for s, q in v.get('rects', {}).items() if q.get('off')], flush=True)
            print('  cards', json.dumps(rr.get('garage_cards')), rr.get('hoverErr'))
            print('  scroll', json.dumps(rr.get('garage_scroll')))
            print('  errs', rr['errs'])
    json.dump(res, open('results_v6_ui.json', 'w'), indent=1)
asyncio.run(main())
