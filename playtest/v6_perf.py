# v6 performance: update() cost at busy moments (lap 11+, 50+ cars, every weapon, crane, pump blast, oil),
# draw calls / triangles, garage 3D preview cost and whether it keeps rendering when hidden, leaks over
# many laps / garage visits / resume cycles, array caps.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game
BOTJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_bot.js')).read()

HEAVY = r"""
({ n, pump }) => {
  const m = M, G = m.G, out = {};
  const T = (k, f) => { const ts = []; for (let i = 0; i < k; i++) { const t0 = performance.now(); f(i); ts.push(performance.now() - t0) } return ts };
  m.start(2); G.state = 'pause';
  Object.assign(G.build, { turret: { id: 'mg', lvl: 4 }, turret2: { id: 'mg2', lvl: 4 }, roof: { id: 'tesla', lvl: 4 }, hood: { id: 'flame', lvl: 4 }, rear: { id: 'exhaust', lvl: 3 }, sides: { id: 'saw', lvl: 4 }, trunk: { id: 'scrapbin', lvl: 3 } }); m.recompute();
  G.wave = 11; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.P.x = 1000; G.P.y = 700; G.S.maxhp = G.P.hp = 1e9;
  if (pump) G.pump = { x: 760, y: 560, res: 30, got: 0, empty: false, hp: 100, id: 1 };
  const types = ['rust', 'spit', 'thief'];
  G.pend = []; for (let i = 0; i < n; i++) G.pend.push({ x: 150 + (i % 12) * 150, y: 150 + Math.floor(i / 12) * (1000 / Math.ceil(n / 12)), t: 0, max: 1, type: types[i % 3] });
  step(1, 1/30, []); for (const e of G.enemies) e.hp = e.max = 1e9;
  G.crane.t = .001; G.spawnT = 1e9;
  let maxParts = 0, maxTexts = 0, maxEbul = 0, maxFires = 0, maxBul = 0, maxMines = 0, blasted = false;
  const ts = T(300, i => { G.fuel = 30; if (G.crane.st === 'idle') G.crane.t = .001; if (pump && i === 150 && G.pump && !G.pump.broken) { G.pump.hp = 1; G.P.x = 700; G.P.y = 560; G.P.vx = 300 } step(1, 1/30, ['KeyW', 'KeyD', 'Space']); if (G.pump && G.pump.broken) blasted = true;
    maxParts = Math.max(maxParts, G.parts.length); maxTexts = Math.max(maxTexts, G.texts.length); maxEbul = Math.max(maxEbul, G.ebul.length); maxFires = Math.max(maxFires, G.fires.length); maxBul = Math.max(maxBul, G.bullets.length); maxMines = Math.max(maxMines, G.mines.length) });
  ts.sort((a, b) => a - b);
  out.update_ms = { mean: +(ts.reduce((a, b) => a + b) / ts.length).toFixed(3), p95: +ts[Math.floor(ts.length * .95)].toFixed(3), max: +ts[ts.length - 1].toFixed(3), enemies: G.enemies.length, blasted };
  out.caps = { maxParts, maxTexts, maxEbul, maxFires, maxBul, maxMines };
  const R = SC.renderer; R.info.autoReset = true;
  SC.render(1/30); out.render = { calls: R.info.render.calls, triangles: R.info.render.triangles, geometries: R.info.memory.geometries, textures: R.info.memory.textures, programs: R.info.programs.length };
  const rs = T(10, () => SC.render(1/30)); out.render_ms = +(rs.reduce((a, b) => a + b) / rs.length).toFixed(1);
  return out;
}
"""

# garage visits: does the preview renderer keep drawing when the garage is hidden? leaks over visits / resumes?
GARAGE = r"""
async ({ visits }) => {
  const m = M, G = m.G, ui = await import('/src/ui.js'), R = SC.renderer, out = { visits: [] };
  const raf = () => new Promise(r => requestAnimationFrame(() => r()));
  const wait = async k => { for (let i = 0; i < k; i++) await raf() };
  m.start(1); G.state = 'pause';
  for (let v = 0; v < visits; v++) {
    G.state = 'play'; G.startT = 0; G.P.intro = false; G.fuel = .001; for (let i = 0; i < 200 && G.state !== 'shop'; i++) m.update(1/30);
    await wait(3);
    const gp = SC.garageView(document.getElementById('bpCanvas')), gi = gp.r.info; gi.autoReset = true;
    const f0 = gi.render.frame; await wait(10); const f1 = gi.render.frame;
    // hover a card (preview a part) and buy one so the car is rebuilt
    G.scrap = 9999; m.buy(0); ui.renderShop(); await wait(3);
    const t0 = performance.now(); for (let i = 0; i < 20; i++) SC.garageFrame(1/60); const gms = (performance.now() - t0) / 20;
    const rec = { visit: v, wave: G.wave, framesWhileShown: f1 - f0, previewCalls: gi.render.calls, previewTris: gi.render.triangles, previewGeoms: gi.memory.geometries, previewTex: gi.memory.textures, previewMs: +gms.toFixed(2), mainGeoms: R.info.memory.geometries, mainTex: R.info.memory.textures, programs: R.info.programs.length, heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null, canvases: document.querySelectorAll('canvas').length };
    // leave: GO, check the preview stops
    document.getElementById('go').click(); G.state = 'pause'; await wait(5); const h0 = gi.render.frame; await wait(15); rec.framesWhileHidden = gi.render.frame - h0;
    // every 3rd visit: save, menu, resume (a new run object, same canvas)
    if (true) { G.state = 'menu'; G.P = null; m.makeObs(); ui.buildMenu(); ui.show('menu'); await wait(3); m.resumeRun(); await wait(3); rec.resumed = G.state; document.getElementById('go').click(); G.state = 'pause'; await wait(3) }
    out.visits.push(rec);
  }
  // a different car after resume: preview rebuild
  return out;
}
"""

LAPS = r"""
async (laps) => {
  const m = M, G = m.G, R = SC.renderer, ui = await import('/src/ui.js'), out = [];
  m.start(0); G.state = 'pause';
  for (let L = 0; L < laps; L++) {
    let maxCalls = 0, maxTris = 0, f = 0, ums = [];
    while (G.state !== 'shop' && f < 30 * 120) { G.P.hp = G.S.maxhp; const t0 = performance.now(); BOT.run(1, 'kite'); ums.push(performance.now() - t0); f++; if (f % 6 === 0) { SC.render(1/5); ui.hud(); ui.texts(SC.project); maxCalls = Math.max(maxCalls, R.info.render.calls); maxTris = Math.max(maxTris, R.info.render.triangles) } }
    G.scrap += 200; BOT.shop(); SC.render(1/30);
    ums.sort((a, b) => a - b);
    out.push({ lap: G.wave, geometries: R.info.memory.geometries, textures: R.info.memory.textures, programs: R.info.programs.length, maxCalls, maxTris, updMean: +(ums.reduce((a, b) => a + b, 0) / ums.length).toFixed(2), updMax: +ums[ums.length - 1].toFixed(2), heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null, parts: G.parts.length, log: G.log.length, logDom: document.querySelectorAll('#logList li').length, fxDivs: document.querySelectorAll('#fx div').length });
    m.nextWave(); G.state = 'pause';
  }
  return out;
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v6perf')
        await g.ev(BOTJS)
        await g.start(2)
        out = {}
        for n, pump in [(24, False), (48, False), (72, False), (48, True)]:
            h = await g.ev(HEAVY, {'n': n, 'pump': pump}); out[f'heavy_{n}_{pump}'] = h; print('HEAVY', n, pump, json.dumps(h), flush=True)
        if os.environ.get('ONLY') == 'heavy':
            json.dump(out, open('results_v6_perf_heavy_idle.json', 'w'), indent=1); await b.close(); return
        await g.ev("M.G.state='play'"); await g.page.wait_for_timeout(500); await g.ev("M.G.state='pause'")
        await g.shot('v6_perf_heavy.png')
        out['garage'] = await g.ev(GARAGE, {'visits': 10}); 
        for v in out['garage']['visits']: print('GARAGE', json.dumps(v), flush=True)
        out['laps'] = await g.ev(LAPS, 15)
        for l in out['laps']: print('LAP', json.dumps(l), flush=True)
        out['errs'] = g.errs
        json.dump(out, open('results_v6_perf.json', 'w'), indent=1)
        print('ERRS', g.errs)
        await b.close()
asyncio.run(main())
