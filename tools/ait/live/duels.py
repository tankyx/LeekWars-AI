"""duels.py <dir> <us>: every free-for-all endgame with 2 leeks left. Per side: life at the duel start, per-turn
damage dealt, no-damage turns, start distance, shackle / shield / heal casts, then who won."""
import sys, json, glob, collections
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools/ait')
from br_night import dist
d, us = sys.argv[1], sys.argv[2]
SHK = {55, 57}; SHIELD = {19, 20, 21, 22, 60, 104}; BUFF = {34, 82}; HEAL = {73, 42}
rows = []
for fn in sorted(glob.glob(d + '/*.json')):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: continue
    L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
    nm = {l['id']: l.get('name') for l in dd['leeks']}
    owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in dd['leeks']}
    life = {i: l['life'] for i, l in L.items()}; cell = {l['id']: l.get('cellPos') for l in dd['leeks']}
    dead = set(); turn = 1; cur = None; duel = None; S_ = {}; ev = None
    def fl():
        if ev is None or duel is None: return
        s = S_[ev['who']]; s['turns'] += 1; s['dealt'] += ev['dmg']; s['nod'] += ev['dmg'] == 0
        s['d0'] += ev['d0']; s['shk'] += ev['shk']; s['shield'] += ev['shield']; s['buff'] += ev['buff']; s['heal_c'] += ev['heal']
        s['close'] += ev['d0'] <= 7
    for a in dd['actions']:
        c = a[0]
        if c == 6: turn = a[1]
        elif c == 7:
            fl(); cur = a[1]
            ev = None
            if duel and cur in duel:
                o = [k for k in duel if k != cur][0]
                ev = {'who': cur, 'dmg': 0, 'd0': dist(cell[cur], cell[o]), 'shk': 0, 'shield': 0, 'buff': 0, 'heal': 0}
        elif c == 10: cell[a[1]] = a[2]
        elif c == 12 and ev is not None and owner.get(cur) == ev['who']:
            ev['shk'] += a[1] in SHK; ev['shield'] += a[1] in SHIELD; ev['buff'] += a[1] in BUFF; ev['heal'] += a[1] in HEAL
        elif c in (101, 107, 110, 108) and a[1] in L:
            life[a[1]] -= a[2]
            if ev is not None and a[1] != ev['who'] and a[1] in (duel or ()): ev['dmg'] += a[2]
        elif c in (103, 104) and a[1] in L: life[a[1]] += a[2]
        elif c == 5 and a[1] in L:
            dead.add(a[1])
            if ev is not None and a[1] == ev['who']: fl(); ev = None
            alive = [k for k in L if k not in dead]
            if len(alive) == 2 and duel is None:
                duel = tuple(alive); t0 = turn
                for k in duel: S_[k] = collections.Counter(life0=life[k])
    fl()
    if duel is None: continue
    alive = [k for k in L if k not in dead]
    for k in duel:
        o = [x for x in duel if x != k][0]
        res = 'draw' if len(alive) == 2 else ('win' if k in alive else 'loss')
        rows.append(dict(fid=fn.split('/')[-1][:-5], who=nm[k], us=nm[k] == us, res=res, life0=S_[k]['life0'], olife0=S_[o]['life0'],
                         lead=S_[k]['life0'] - S_[o]['life0'], **{x: S_[k][x] for x in ('turns', 'dealt', 'nod', 'd0', 'shk', 'shield', 'buff', 'heal_c', 'close')}))
def summ(rs, lab):
    if not rs: print(lab, 'none'); return
    T = sum(r['turns'] for r in rs) or 1
    n = len(rs); w = sum(r['res'] == 'win' for r in rs); dr = sum(r['res'] == 'draw' for r in rs)
    print('%-26s n %3d  win %3.0f%% draw %3.0f%% | lead0 %+5.0f | dmg/turn %4.0f  no-dmg %3.0f%%  start-dist %4.1f  close<=7 %3.0f%% | per turn: shk %.2f shield %.2f buff %.2f heal %.2f' % (
        lab, n, 100 * w / n, 100 * dr / n, sum(r['lead'] for r in rs) / n, sum(r['dealt'] for r in rs) / T, 100 * sum(r['nod'] for r in rs) / T,
        sum(r['d0'] for r in rs) / T, 100 * sum(r['close'] for r in rs) / T, sum(r['shk'] for r in rs) / T, sum(r['shield'] for r in rs) / T,
        sum(r['buff'] for r in rs) / T, sum(r['heal_c'] for r in rs) / T))
U = [r for r in rows if r['us']]; O = [r for r in rows if not r['us']]
summ(U, 'us'); summ([r for r in U if r['lead'] > 0], 'us, ahead at start'); summ([r for r in U if r['lead'] <= 0], 'us, behind at start')
summ([r for r in O if r['res'] == 'win'], 'others, duel winners'); summ([r for r in O if r['res'] == 'loss'], 'others, duel losers')
summ([r for r in O if r['lead'] > 0], 'others, ahead at start'); summ([r for r in O if r['lead'] > 300], 'others, ahead by 300+')
for r in U: print('  %s %-4s life %4d vs %4d  %2d turns dealt %5d no-dmg %2d d0 %.1f shk %d' % (r['fid'], r['res'], r['life0'], r['olife0'], r['turns'], r['dealt'], r['nod'], r['d0'] / max(1, r['turns']), r['shk']))
