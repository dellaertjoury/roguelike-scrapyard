# v5 misc checks: cones riding ramps, one theft per thief + hose cooldown, quitLap on an elite lap, abort-confirm state,
# close-the-tab during the 'out of fuel' sign, enemy speed pegged to the player's top speed (V8).
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
SETUP = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v5_collide.py')).read().split('SETUP = r"""')[1].split('"""')[0]
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5misc')
        await g.ev(BOTJS); await g.start(0); await g.ev(SETUP)
        out = {}
        out['coneRamp'] = await g.ev(r"""() => { const G = ARENA(0); const d = 0, c = 1, s = 0; G.ramps = [{ x: 1000, y: 680, d, c, s, L: 150, W: 130, H: 30, cx: 1075, cy: 680, lx: 1320, ly: 680, run: 600 }];
          G.cones = [{ hx: 980, hy: 680 }]; M.resetCones(); const cn = G.cones[0]; cn.vx = 300; cn.vy = 0; cn.vz = 0; let maxZ = 0, endX = 0; G.P.x = 300; G.P.y = 300;
          for (let i = 0; i < 60; i++) { step(1, 1/30, []); maxZ = Math.max(maxZ, cn.z) } return { maxZ: +maxZ.toFixed(1), endX: Math.round(cn.x), endZ: +cn.z.toFixed(1) } }""")
        out['thief'] = await g.ev(r"""() => { const G = ARENA(1, 6); const P = G.P; P.x = 1000; P.y = 680; G.fuel = 30;
          G.pend = [{ x: 1150, y: 680, t: 0, max: 1, type: 'thief' }, { x: 850, y: 680, t: 0, max: 1, type: 'thief' }]; step(1, 1/30, []); for (const e of G.enemies) { e.hp = e.max = 1e6 }
          const ev = []; let prev = new Map();
          for (let i = 0; i < 30 * 40; i++) { P.x = 1000; P.y = 680; P.vx = P.vy = 0; G.fuel = Math.max(G.fuel, 10); step(1, 1/30, []);
            for (const e of G.enemies) { const h = !!e.hose; if (h !== !!prev.get(e)) ev.push({ t: +G.time.toFixed(1), id: G.enemies.indexOf(e), hose: h, stolen: +(e.stolen || 0).toFixed(1) }); prev.set(e, h) } }
          return { events: ev, perThief: G.enemies.map(e => +(e.stolen || 0).toFixed(1)), hooksPerThief: G.enemies.map((e, i) => ev.filter(x => x.id === i && x.hose).length) } }""")
        out['quitElite'] = await g.ev(r"""() => { const m = M, G = m.G; m.start(1); G.state = 'pause'; G.wave = 4; m.nextWave(); G.state = 'pause'; step(30 * 6, 1/30, ['KeyW']); const had = G.enemies.some(e => e.elite);
          G.state = 'play'; m.quitLap(); while (G.state !== 'shop') m.update(1/30); const w = G.wave; m.nextWave(); G.state = 'pause'; step(30 * 6, 1/30, ['KeyW']); return { eliteBefore: had, waveAfterQuit: w, waveReplayed: G.wave, eliteAgain: G.enemies.some(e => e.elite) || G.pend.some(p => p.elite), banner: G.banner && G.banner.elite } }""")
        # enemy speed pegged to the player's top speed: V8 lvl 3
        out['v8'] = await g.ev(r"""() => { const res = []; for (const lv of [0, 3]) { const G = ARENA(0, 4, lv ? [['hood', 'v8', lv]] : []); G.pend = [{ x: 1500, y: 300, t: 0, max: 1, type: 'rust' }]; step(1, 1/30, []); res.push({ v8: lv, top: Math.round(G.S.top), rustSpd: Math.round(G.enemies[0].spd), ratio: +(G.enemies[0].spd / G.S.top).toFixed(3) }) } return res }""")
        # close the tab during the 'out of fuel' sign
        await g.ev("() => { const m = M, G = m.G; m.start(0); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.fuel = .001; step(3); }")
        st = await g.ev("() => ({ state: M.G.state, scrap: M.G.scrap, save: localStorage.getItem('ottokeirkhof-run') })")
        await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached', timeout=60000); await g.ev(INSTALL)
        out['closeDuringClear'] = {'stateBefore': st['state'], 'saveBefore': st['save'] is not None, 'panelAfterReload': await g.ev("() => !document.getElementById('contPanel').hidden")}
        # abort confirm state: click once, then click elsewhere, then click abort again -> aborted with one more click?
        await g.ev("() => { const m = M, G = m.G; m.start(0); G.state = 'shop'; m.saveRun(); G.state = 'menu' }")
        await g.page.reload(); await g.page.wait_for_selector('#loading', state='detached', timeout=60000); await g.ev(INSTALL)
        await g.ev("document.getElementById('contAbort').click()"); await g.page.wait_for_timeout(200)
        await g.page.mouse.click(5, 5); await g.page.wait_for_timeout(2000)
        armed = await g.ev("() => document.getElementById('contAbort').classList.contains('sure')")
        await g.ev("document.getElementById('contAbort').click()")
        out['abortArmed'] = {'stillArmedAfterClickingElsewhere2s': armed, 'saveAfterNextSingleClick': await g.ev("() => !!localStorage.getItem('ottokeirkhof-run')")}
        print(json.dumps(out, indent=1))
        json.dump({**out, 'errs': g.errs}, open('results_v5_misc.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
