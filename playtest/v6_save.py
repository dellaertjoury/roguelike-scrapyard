# v6 saved runs: round-trip fidelity over a real page reload, continue/abort flow, death clears, mid-lap quit,
# corrupted saves, save exploits, localStorage unavailable.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game, INSTALL
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()
KEY = 'ottokeirkhof-run'
OUT = {}

SNAP = r"""() => { const G = M.G; return { state: G.state, car: G.car && G.car.id, wave: G.wave, retry: !!G.retry, scrap: G.scrap, score: G.score, wrecks: G.wrecks,
  bestDrift: G.bestDrift, build: JSON.parse(JSON.stringify(G.build)), offer: JSON.parse(JSON.stringify(G.offer)), rerollCost: G.rerollCost,
  hp: G.P && G.P.hp, maxhp: G.S && G.S.maxhp, nitro: G.P && G.P.nitro, towerPos: G.towerPos, side: G.crane && G.crane.side,
  tower: (G.obs.find(o => o.k === 'tower') || {}), top: G.S && G.S.top, shopVisible: !document.getElementById('shop').classList.contains('hide'),
  title: document.getElementById('shopTitle') && document.getElementById('shopTitle').textContent } }"""

# play a lap with the kiting bot (invulnerable) for n frames, then run the tank dry to reach the garage
TOSHOP = r"""(n) => { const G = M.G; if (G.state !== 'play' && G.state !== 'pause') return G.state;
  let f = 0; while (f++ < n && (G.state === 'play' || G.state === 'pause')) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) }
  G.state = 'play'; G.fuel = .001; let k = 0; while (G.state !== 'shop' && k++ < 400) { BOT.run(1, 'kite'); G.P.hp = Math.max(G.P.hp, 5) }
  return G.state }"""

async def reload(g):
    await g.page.reload()
    await g.page.wait_for_selector('#loading', state='detached', timeout=60000)
    await g.ev(INSTALL); await g.ev(BOTJS)

def diff(a, b, keys):
    return {k: [a.get(k), b.get(k)] for k in keys if json.dumps(a.get(k), sort_keys=True) != json.dumps(b.get(k), sort_keys=True)}

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6save')
        await g.ev(BOTJS)
        # ---------- 1. round trip ----------
        await g.ev("() => { M.start(1); M.G.state = 'pause' }")
        print('toShop', await g.ev(TOSHOP, 30 * 25))
        await g.ev("() => { const G = M.G; G.scrap = 500; M.buy(0); M.toggleLock(1); G.offer[2].tier = 3; G.offer[3].tier = 2; M.reroll(); M.toggleLock(2); G.P.hp = 37.25; G.P.nitro = .33; G.crane.side = 1; G.bestDrift = 777; G.score += 12345; M.saveRun() }")
        before = await g.ev(SNAP)
        raw = await g.ev(f"localStorage.getItem('{KEY}')")
        OUT['saveBytes'] = len(raw)
        await reload(g)
        menu = await g.ev("""() => ({ state: M.G.state, contHidden: document.getElementById('contPanel').hidden, hasSave: document.getElementById('menu').classList.contains('hasSave'),
            text: document.getElementById('contPanel').innerText })""")
        # car cards blocked while a save exists
        await g.page.click('.car[data-i="0"]', force=True); await g.page.wait_for_timeout(200)
        blocked = await g.ev("() => ({ state: M.G.state, nudge: document.getElementById('contPanel').classList.contains('nudge'), save: !!localStorage.getItem('ottokeirkhof-run') })")
        await g.page.click('#contGo'); await g.page.wait_for_timeout(500)
        after = await g.ev(SNAP)
        keys = ['car', 'wave', 'retry', 'scrap', 'score', 'wrecks', 'bestDrift', 'build', 'offer', 'rerollCost', 'hp', 'maxhp', 'nitro', 'towerPos', 'side', 'top']
        OUT['roundtrip'] = {'menu': menu, 'cardClick': blocked, 'diff': diff(before, after, keys), 'state': after['state'], 'shopVisible': after['shopVisible'],
                            'tower_matches_pos': abs(after['tower'].get('x', 0) - (after['towerPos'] or {}).get('x', -1)) < 1e-6, 'title': after['title'],
                            'before': {k: before[k] for k in ['wave', 'scrap', 'hp', 'nitro', 'side', 'rerollCost', 'towerPos']}, 'offer_before': before['offer'], 'offer_after': after['offer']}
        print('ROUNDTRIP', json.dumps(OUT['roundtrip'])[:1500])
        await g.shot('v6_save_resumed_garage.png')
        # continue -> next lap plays normally
        await g.page.click('#go'); await g.page.wait_for_timeout(300)
        nl = await g.ev(r"""() => { const G = M.G; G.state = 'pause'; const w0 = G.wave, tower = G.obs.find(o => o.k === 'tower');
            let firstSpawn = null, t0 = G.time; BOT.run(30 * 20, 'kite', () => { if (firstSpawn == null && G.enemies.length) firstSpawn = +(G.time - t0).toFixed(2); G.P.hp = Math.max(G.P.hp, 5) });
            return { waveAfterGo: w0, state: G.state, enemies: G.enemies.length, firstSpawn, fuel: +G.fuel.toFixed(1), tower: [tower.x, tower.y], towerPos: G.towerPos, craneSide: G.crane.side, nan: [G.P.x, G.P.y, G.P.hp].some(v => !isFinite(v)), save_still_garage: JSON.parse(localStorage.getItem('ottokeirkhof-run')).wave } }""")
        OUT['continueLap'] = nl; print('CONTINUE', json.dumps(nl))
        # ---------- 4. quit mid-lap (close tab) then reload: back in the last garage ----------
        mid = await g.ev("() => ({ wave: M.G.wave, scrap: M.G.scrap, hp: M.G.P.hp, wrecks: M.G.wrecks })")
        await reload(g)
        await g.page.click('#contGo'); await g.page.wait_for_timeout(400)
        a2 = await g.ev(SNAP)
        OUT['midLapReload'] = {'midLap': mid, 'resumed': {k: a2[k] for k in ['state', 'wave', 'scrap', 'hp', 'wrecks', 'title']}}
        print('MIDLAP', json.dumps(OUT['midLapReload']))
        # pause -> main menu mid lap: hint text says the run is lost; is it?
        await g.page.click('#go'); await g.page.wait_for_timeout(300)
        await g.ev("() => { M.G.state = 'play' }"); await g.page.keyboard.press('Escape'); await g.page.wait_for_timeout(300)
        hint = await g.ev("() => [...document.querySelectorAll('#pause *')].map(e => e.children.length ? '' : e.textContent).filter(s => s.includes('menu') || s.includes('Hoofd')).join(' | ')")
        await g.page.click('#pMenu'); await g.page.wait_for_timeout(400)
        pm = await g.ev("() => ({ state: M.G.state, contShown: !document.getElementById('contPanel').hidden, save: JSON.parse(localStorage.getItem('ottokeirkhof-run') || 'null') && JSON.parse(localStorage.getItem('ottokeirkhof-run')).wave })")
        OUT['pauseToMenu'] = {'hint': hint, **pm}; print('PAUSEMENU', json.dumps(OUT['pauseToMenu']))
        await g.shot('v6_save_menu_panel.png')
        # ---------- quitLap (pause -> garage) then reload ----------
        await g.page.click('#contGo'); await g.page.wait_for_timeout(300)
        q = await g.ev(r"""() => { const G = M.G, w = G.wave, off0 = G.offer.map(o => o.id + o.tier).join(','), rc0 = G.rerollCost, sc0 = G.scrap;
            M.nextWave(); G.state = 'pause'; step(10, 1/30, []); // still in the countdown
            M.quitLap(); let k = 0; while (G.state !== 'shop' && k++ < 200) M.update(1/30);
            return { waveBefore: w, waveAfter: G.wave, retry: G.retry, state: G.state, scrapDelta: G.scrap - sc0, offerBefore: off0, offerAfter: G.offer.map(o => o.id + o.tier).join(','), rerollCostBefore: rc0, rerollCostAfter: G.rerollCost, saveRetry: JSON.parse(localStorage.getItem('ottokeirkhof-run')).retry } }""")
        await reload(g); await g.page.click('#contGo'); await g.page.wait_for_timeout(300)
        q2 = await g.ev(SNAP)
        nx = await g.ev("() => { M.nextWave(); M.G.state = 'pause'; return M.G.wave }")
        OUT['quitLapReload'] = {**q, 'resumedTitle': q2['title'], 'resumedRetry': q2['retry'], 'waveAfterGo': nx}
        print('QUITLAP', json.dumps(OUT['quitLapReload']))
        # free reroll exploit: count distinct offers from 10 countdown quits, scrap spent
        fr = await g.ev(r"""() => { const G = M.G; let k = 0; while (G.state !== 'shop' && k++ < 400) { M.quitLap(); for (let i = 0; i < 100 && G.state !== 'shop'; i++) M.update(1/30) }
            const sc0 = G.scrap, w0 = G.wave, offers = new Set(); let simT = 0;
            for (let i = 0; i < 10; i++) { const t0 = G.time; M.nextWave(); for (let j = 0; j < 3; j++) M.update(1/30); M.quitLap(); while (G.state !== 'shop') M.update(1/30); simT += G.time - t0; offers.add(G.offer.map(o => o.id).sort().join(',')) }
            return { scrapSpent: sc0 - G.scrap, waveStart: w0, waveEnd: G.wave, distinctOffers: offers.size, secondsPerReroll: +(simT / 10).toFixed(2), rerollCost: G.rerollCost } }""")
        OUT['freeReroll'] = fr; print('FREEREROLL', json.dumps(fr))
        # v6: quit after earning scrap in the lap: the lap's scrap is forfeited, same shop and reroll price come back
        qf = await g.ev(r"""() => { const G = M.G; let k = 0; while (G.state !== 'shop' && k++ < 400) { M.quitLap(); for (let i = 0; i < 100 && G.state !== 'shop'; i++) M.update(1/30) }
            const res = []; 
            for (let c = 0; c < 6; c++) {
              const sc0 = G.scrap, off0 = G.offer.map(o => o.id + ':' + o.tier + (o.locked ? 'L' : '')).join(','), rc0 = G.rerollCost, w0 = G.wave, hp0 = G.P.hp;
              M.nextWave(); G.state = 'pause'; let f = 0; BOT.run(30 * 12, 'kite', () => { G.P.hp = Math.max(G.P.hp, 5); G.P.inv = 1 });
              // hand out scrap pieces right on the car, plus a drift bank, so this lap has income
              G.scraps.push({ x: G.P.x, y: G.P.y, vx: 0, vy: 0, v: 5, t: 1 }); G.scrap += 0; step(3); const midLap = G.scrap - sc0;
              G.scraps.push({ x: G.P.x + 30, y: G.P.y, vx: 0, vy: 0, v: 4, t: 1 }); // still on the ground at quit (inside magnet*2)
              G.state = 'pause'; M.quitLap(); let n = 0; while (G.state !== 'shop' && n++ < 300) M.update(1/30);
              res.push({ cycle: c, waveBefore: w0, waveAfter: G.wave, earnedMidLap: midLap, scrapBefore: sc0, scrapAfter: G.scrap, sameOffer: off0 === G.offer.map(o => o.id + ':' + o.tier + (o.locked ? 'L' : '')).join(','), rerollCostBefore: rc0, rerollCostAfter: G.rerollCost, hpBefore: +hp0.toFixed(1), hpAfter: +G.P.hp.toFixed(1), lapScrap0: G.lapScrap0, logTail: G.log.slice(-2).map(r => r.s) });
            }
            // reroll then quit: the rerolled shop and the raised price stay
            G.scrap += 100; const rc = G.rerollCost; M.reroll(); const offR = G.offer.map(o => o.id).join(','); M.nextWave(); G.state = 'pause'; step(40); M.quitLap(); let n2 = 0; while (G.state !== 'shop' && n2++ < 300) M.update(1/30);
            const afterReroll = { rerollCostBefore: rc, rerollCostAfterQuit: G.rerollCost, sameRerolledOffer: offR === G.offer.map(o => o.id).join(',') };
            // buy, then quit: the sold card stays sold
            const bi = G.offer.findIndex(o => !o.sold && M.price(o) <= G.scrap); const bought = bi >= 0 && M.buy(bi); M.nextWave(); G.state = 'pause'; step(40); M.quitLap(); let n3 = 0; while (G.state !== 'shop' && n3++ < 300) M.update(1/30);
            const afterBuy = { bought, soldStill: bi >= 0 ? !!G.offer[bi].sold : null };
            return { cycles: res, afterReroll, afterBuy } }""")
        OUT['quitFarm'] = qf; print('QUITFARM', json.dumps(qf)[:3000])
        # reroll / buy then reload: does reload undo it?
        ex = await g.ev(r"""() => { const G = M.G; G.scrap = 200; M.saveRun(); const o0 = G.offer.map(o => o.id).join(); M.reroll(); const o1 = G.offer.map(o => o.id).join(), s1 = G.scrap; const okb = M.buy(0); return { o0, o1, s1, scrapAfterBuy: G.scrap, bought: okb, build: JSON.stringify(G.build) } }""")
        await reload(g); await g.page.click('#contGo'); await g.page.wait_for_timeout(300)
        ex2 = await g.ev("() => ({ offer: M.G.offer.map(o => o.id).join(), scrap: M.G.scrap, build: JSON.stringify(M.G.build), sold0: M.G.offer[0].sold })")
        OUT['rerollBuyReload'] = {'before': ex, 'after': ex2, 'reroll_undone': ex2['offer'] == ex['o0'], 'buy_kept': ex2['build'] == ex['build'] and ex2['scrap'] == ex['scrapAfterBuy']}
        print('REROLLBUY', json.dumps(OUT['rerollBuyReload']))
        # ---------- 2. abort flow ----------
        await reload(g)
        ab = {}
        await g.page.click('#contAbort'); await g.page.wait_for_timeout(150)
        ab['afterOne'] = await g.ev("() => ({ txt: document.getElementById('contAbort').textContent, save: !!localStorage.getItem('ottokeirkhof-run') })")
        await g.shot('v6_save_abort_sure.png')
        await g.page.click('#contAbort'); await g.page.wait_for_timeout(150)
        ab['afterTwo'] = await g.ev("() => ({ save: !!localStorage.getItem('ottokeirkhof-run'), hidden: document.getElementById('contPanel').hidden, hasSave: document.getElementById('menu').classList.contains('hasSave') })")
        await g.page.click('.car[data-i="2"]'); await g.page.wait_for_timeout(300)
        ab['carStarts'] = await g.ev("() => ({ state: M.G.state, car: M.G.car.id, wave: M.G.wave })")
        OUT['abort'] = ab; print('ABORT', json.dumps(ab))
        # ---------- 3. death clears ----------
        await g.ev("() => { M.G.state = 'pause' }")
        print('toShop', await g.ev(TOSHOP, 60))
        d = await g.ev(r"""() => { const G = M.G, had = !!localStorage.getItem('ottokeirkhof-run'); M.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; step(5);
            G.P.inv = 0; G.ebul.push({ x: G.P.x, y: G.P.y, vx: 0, vy: 0, life: 1, dmg: 9999 }); step(2); const st = G.state; let k = 0; while (G.state !== 'over' && k++ < 200) M.update(1/30);
            return { hadSave: had, stateAfterHit: st, final: G.state, saveAfter: localStorage.getItem('ottokeirkhof-run') } }""")
        await g.page.wait_for_timeout(300); await g.page.click('#again'); await g.page.wait_for_timeout(300)
        d['menuContHidden'] = await g.ev("() => document.getElementById('contPanel').hidden")
        OUT['death'] = d; print('DEATH', json.dumps(d))
        # dying in the clear phase (hit on the frame the tank empties) and the save
        d2 = await g.ev(r"""() => { const G = M.G; M.start(0); G.state = 'pause'; G.startT = 0; G.P.intro = false; step(5); G.fuel = .01; G.P.hp = 1; G.P.inv = 0;
            G.ebul.push({ x: G.P.x, y: G.P.y, vx: 0, vy: 0, life: 1, dmg: 50 }); step(1); const st = G.state; let k = 0; while (!['shop','over'].includes(G.state) && k++ < 200) M.update(1/30);
            return { stateAfterFrame: st, final: G.state, hp: G.P.hp, save: !!localStorage.getItem('ottokeirkhof-run') } }""")
        OUT['deathOnEmptyFrame'] = d2; print('DEATH2', json.dumps(d2))
        await g.ev("() => { M.clearRun(); M.G.state = 'menu' }")
        # ---------- 5. corrupted / odd saves ----------
        good = json.loads(raw)
        def mk(**kw):
            s = dict(good); s.update(kw); return json.dumps(s)
        cases = {
            'garbage': 'garbage{{', 'jsonString': '"hello"', 'null': 'null', 'array': '[1,2]', 'empty': '',
            'wrongVersion': mk(v=2), 'noVersion': json.dumps({k: v for k, v in good.items() if k != 'v'}),
            'unknownParts': mk(build={'turret': {'id': 'laser', 'lvl': 2}, 'roof': {'id': 'cage', 'lvl': 9}, 'bogus': {'id': 'mg', 'lvl': 1}}, offer=[{'id': 'laser'}, {'id': 'v8', 'tier': 7}, None, 5]),
            'carOutOfRange': mk(car=7), 'carNegative': mk(car=-1), 'carString': mk(car='1'), 'carFloat': mk(car=1.5),
            'negativeScrap': mk(scrap=-500), 'scrapString': mk(scrap='lots'), 'scrapHuge': mk(scrap=1e12),
            'wave0': mk(wave=0), 'waveString': mk(wave='5'), 'waveHuge': mk(wave=100000),
            'offerString': mk(offer='abc'), 'offerObject': mk(offer={'a': 1}), 'buildString': mk(build='xyz'), 'buildNull': mk(build=None),
            'hpString': mk(hp='abc'), 'hpZero': mk(hp=0), 'hpHuge': mk(hp=1e9), 'hpNegative': mk(hp=-5), 'nitroString': mk(nitro='x'),
            'towerBad': mk(towerPos={'x': 'a', 'y': None}), 'towerNull': mk(towerPos=None), 'towerOutside': mk(towerPos={'x': -500, 'y': 5000}),
            'side5': mk(side=5), 'rerollMissing': json.dumps({k: v for k, v in good.items() if k != 'rerollCost'}), 'rerollNeg': mk(rerollCost=-5),
            'partial': json.dumps({'v': 1, 'car': 0, 'wave': 3}), 'tString': mk(t='yesterday'),
            'lvlOverMax': mk(build={'turret': {'id': 'mg', 'lvl': 5}}), 'slotMismatch': mk(build={'turret': {'id': 'cage', 'lvl': 1}}),
            'offer9': mk(offer=[{'id': 'mg'}] * 9), 'offerTierStr': mk(offer=[{'id': 'mg', 'tier': '2'}]), 'offerEmpty': mk(offer=[]),
            'hpOverMax': mk(hp=99999), 'towerCentre': mk(towerPos={'x': 1000, 'y': 680}), 'sideNull': mk(side=None), 'nitroNull': mk(nitro=None),
            'protoBuild': '{"v":1,"car":0,"wave":2,"scrap":1,"score":1,"wrecks":1,"bestDrift":0,"hp":50,"build":{"__proto__":{"id":"mg","lvl":1}},"offer":[]}',
            'retryTrue': mk(retry=True), 'lockedSoldStrings': mk(offer=[{'id': 'mg', 'locked': 'yes', 'sold': 'no'}]),
        }
        cres = {}
        for name, val in cases.items():
            await g.ev("(v) => localStorage.setItem('ottokeirkhof-run', v)", val)
            ne = len(g.errs)
            await reload(g)
            r = await g.ev("""() => ({ panel: !document.getElementById('contPanel').hidden, text: document.getElementById('contPanel').innerText.replace(/\\n/g,' | ').slice(0, 160) })""")
            if r['panel']:
                try:
                    await g.page.click('#contGo', timeout=3000); await g.page.wait_for_timeout(300)
                except Exception as e:
                    r['clickErr'] = str(e)[:100]
                r['after'] = await g.ev(r"""() => { const G = M.G; if (!G.P) return { state: G.state };
                    const s = { state: G.state, wave: G.wave, waveType: typeof G.wave, scrap: G.scrap, hp: G.P.hp, maxhp: G.S.maxhp, nitro: G.P.nitro, rerollCost: G.rerollCost, nOffer: G.offer.length, build: Object.keys(G.build).join(','), tower: G.towerPos, side: G.crane && G.crane.side, crA: G.crane && G.crane.a,
                      shopShown: !document.getElementById('shop').classList.contains('hide'), cards: document.querySelectorAll('#cards .card').length, rerollBtn: document.getElementById('reroll').textContent, title: document.getElementById('shopTitle').textContent };
                    if (G.state === 'shop') { try { M.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; step(30 * 6, 1/30, ['KeyW', 'KeyD']); s.played = { state: G.state, wave: G.wave, x: G.P.x, y: G.P.y, hp: G.P.hp, nan: ![G.P.x, G.P.y, G.P.hp, G.P.nitro].every(isFinite), enemies: G.enemies.length, enemyNan: G.enemies.some(e => !isFinite(e.x) || !isFinite(e.spd)), towerObs: G.obs.filter(o => o.k === 'tower').map(o => [o.x, o.y]) } } catch (e) { s.playErr = String(e) } }
                    return s }""")
            r['newErrors'] = g.errs[ne:]
            cres[name] = r
            print('CORRUPT', name, json.dumps(r)[:700])
            await g.ev("() => { M.clearRun(); M.G.state = 'menu' }")
        OUT['corrupt'] = cres
        await b.close()
        # ---------- 7. localStorage unavailable ----------
        for mode in ['setThrows', 'noStorage']:
            b2 = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            pg = await b2.new_page(viewport={'width': 1366, 'height': 768})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text and 'Failed to load' not in m.text else None)
            await pg.route('**/three.module.js', lambda r: r.fulfill(path='/home/claude/vend/node_modules/three/build/three.module.js', content_type='application/javascript'))
            await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
            if mode == 'setThrows':
                await pg.add_init_script("Storage.prototype.setItem = function () { throw new DOMException('QuotaExceededError', 'QuotaExceededError') }")
            else:
                await pg.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('SecurityError', 'SecurityError') } })")
            await pg.goto(os.environ.get('GAME_URL'))
            res = {'mode': mode}
            try:
                await pg.wait_for_selector('#loading', state='detached', timeout=30000)
                await pg.evaluate(INSTALL); await pg.evaluate(BOTJS)
                await pg.click('.car[data-i="0"]'); await pg.wait_for_timeout(300)
                await pg.evaluate("M.G.state='pause'")
                res['toShop'] = await pg.evaluate(TOSHOP, 60)
                res['buy'] = await pg.evaluate("() => { M.G.scrap = 100; return M.buy(0) }")
                await pg.click('#go'); await pg.wait_for_timeout(200)
                await pg.evaluate("M.G.state='pause'"); await pg.click('#pMenu'); await pg.wait_for_timeout(300)
                res['menu'] = await pg.evaluate("() => ({ state: M.G.state, panel: !document.getElementById('contPanel').hidden })")
                await pg.click('.car[data-i="1"]'); await pg.wait_for_timeout(300)
                res['restart'] = await pg.evaluate("() => M.G.state")
            except Exception as e:
                res['exc'] = str(e)[:300]
            res['errors'] = errs
            OUT['noStorage_' + mode] = res; print('NOSTORAGE', json.dumps(res))
            await b2.close()
        json.dump(OUT, open('results_v6_save.json', 'w'), indent=1)
asyncio.run(main())
