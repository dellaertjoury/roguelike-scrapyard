# v5 ram damage both ways: player -> enemy and self-damage at several closing speeds, per car, with ram parts.
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from harness import open_game

RAM = r"""
({ car, parts, v, lap, etype, who, boost, realHp }) => {
  const m = M, G = m.G; m.start(car); G.state = 'pause';
  for (const [slot, id, l] of parts) G.build[slot] = { id, lvl: l }; m.recompute();
  G.wave = lap - 1; m.nextWave(); G.state = 'pause'; G.startT = 0; G.P.intro = false; G.spawnT = 1e9; G.pumpT = 1e9; G.crane.t = 1e9;
  G.obs = []; G.ramps = []; G.oil = []; G.cones = []; G.W.mg = 0; G.W.mg2 = 0; G.W.saw = 0; G.W.mines = 0; // no guns: ram only
  const P = G.P; P.x = 700; P.y = 680; P.a = 0; P.vx = who === 'player' ? v : 0; P.vy = 0; P.hp = G.S.maxhp; P.inv = 0; P.nitro = 1;
  const EX = 700 + 80 + 60; G.pend.push({ x: EX, y: 680, t: 0, max: 1, type: etype }); step(1, 1/30, []);
  const e = G.enemies[0]; e.cd = 1e9; e.charge = 0; e.a = Math.PI; e.x = EX; e.y = 680; e.vx = who === 'enemy' ? -v : 0; e.vy = 0; const spd0 = e.spd;
  if (!realHp) e.hp = e.max = 1e6;
  const hp0 = P.hp, ehp0 = e.hp; let contact = null, frames = 0, relSeen = 0;
  for (let i = 0; i < 90; i++) {
    if (contact == null) { if (who === 'player') { P.vx = v; P.vy = 0; P.a = 0 } else { e.vx = -v; e.vy = 0; e.a = Math.PI; P.vx = 0; P.vy = 0 } }
    e.spd = contact == null ? (who === 'enemy' ? v : 0) : 0; e.cd = 1e9;
    const keys = boost && contact == null ? ['ShiftLeft', 'KeyW'] : [];
    const d0 = Math.hypot(e.x - P.x, e.y - P.y);
    if (contact == null && d0 < P.r + e.r + Math.max(v, 50) / 30 + 2) relSeen = who === 'player' ? P.vx - e.vx : P.vx - e.vx;
    step(1, 1/30, keys); frames++;
    if (contact == null && (e.dead || e.hp < ehp0 || P.hp < hp0)) contact = i;
    if (contact != null && i > contact + 20) break;
  }
  const out = { car: G.car.id, parts: parts.map(p => p[1] + p[2]).join('+') || 'none', v, lap, etype, who, boost: !!boost, realHp: !!realHp,
    dealt: +(ehp0 - Math.max(0, e.dead ? 0 : e.hp)).toFixed(1), killed: !!e.dead, enemyMaxHp: ENEMYHP(lap, etype), self: +(hp0 - P.hp).toFixed(1), maxhp: G.S.maxhp, selfPct: +((hp0 - P.hp) / G.S.maxhp * 100).toFixed(1),
    ram: +(G.S.ram * G.S.mass).toFixed(2), guard: +G.S.ramGuard.toFixed(2), armor: +Math.min(.7, G.S.armor).toFixed(2), contactFrame: contact };
  return out;
  function ENEMYHP(l, t) { return Math.round(D.ENEMY(l)[t].hp) }
}
"""

async def main():
    async with async_playwright() as pw:
        b, g = await open_game(pw, 'v5ram')
        await g.start(0)
        out = []
        configs = [[], [['front', 'plow', 3]], [['front', 'bullbar', 3]], [['front', 'spikes', 3]], [['trunk', 'ballast', 3]], [['front', 'plow', 3], ['trunk', 'ballast', 3]]]
        for car in [0, 1, 2]:
            for parts in configs:
                for v in [80, 150, 220, 285]:
                    r = await g.ev(RAM, {'car': car, 'parts': parts, 'v': v, 'lap': 1, 'etype': 'rust', 'who': 'player', 'boost': False, 'realHp': False}); out.append(r)
                r = await g.ev(RAM, {'car': car, 'parts': parts, 'v': 300, 'lap': 1, 'etype': 'rust', 'who': 'player', 'boost': True, 'realHp': False}); out.append(r)
        # real-hp kills by lap (does one ram kill? self cost per kill)
        for car in [0, 1, 2]:
            for lap in [1, 3, 5, 8, 10]:
                for etype in ['rust', 'spit', 'thief']:
                    r = await g.ev(RAM, {'car': car, 'parts': [], 'v': [285, 255, 215][car], 'lap': lap, 'etype': etype, 'who': 'player', 'boost': False, 'realHp': True}); out.append(r)
        # being rammed while parked
        for car in [0, 1, 2]:
            for lap in [1, 5, 10]:
                for v in [100, 160]:
                    r = await g.ev(RAM, {'car': car, 'parts': [], 'v': v, 'lap': lap, 'etype': 'rust', 'who': 'enemy', 'boost': False, 'realHp': False}); out.append(r)
        for r in out: print(json.dumps(r))
        json.dump({'rams': out, 'errs': g.errs}, open('results_v5_ram.json', 'w'), indent=1)
        await b.close()
asyncio.run(main())
