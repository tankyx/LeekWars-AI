"""endg.py <dir> <farmer name>: life of the last 3 / last 2 when the field shrinks, for fights with us."""
import sys, os, json, glob
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools/ait')
from br_night import dist
d = sys.argv[1]; us = sys.argv[2]
for fn in sorted(glob.glob(d + '/*.json')):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: continue
    names = {}
    for side in ('leeks1', 'leeks2'):
        pass
    L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
    me = None
    for l in dd['leeks']:
        if not l.get('summon') and l.get('name') == us: me = l['id']
    if me is None or me not in L: continue
    owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in dd['leeks']}
    nm = {l['id']: l.get('name') for l in dd['leeks']}
    life = {i: l['life'] for i, l in L.items()}; mx = dict(life); cell = {i: l.get('cellPos') for i, l in L.items()}
    died = {}; turn = 1; cur = None; snaps = {}; log = []
    for a in dd['actions']:
        c = a[0]
        if c == 6: turn = a[1]
        elif c == 7: cur = a[1]
        elif c == 10 and a[1] in cell: cell[a[1]] = a[2]
        elif c in (101, 107, 110, 108) and a[1] in L:
            life[a[1]] -= a[2]
            if len(L) - len(died) <= 2 and me not in died: log.append((turn, nm.get(owner.get(cur)), 'hits', nm.get(a[1]), a[2], c))
        elif c in (103, 104) and a[1] in L: life[a[1]] += a[2]
        elif c == 5 and a[1] in L:
            died[a[1]] = turn
            n = len(L) - len(died)
            if me not in died and n in (3, 2) and n not in snaps:
                snaps[n] = (turn, {nm.get(i) + ('*' if i == me else ''): '%d/%d d%d' % (life[i], mx[i], dist(cell[i], cell[me])) for i in L if i not in died})
    res = 'WIN' if me not in died else 'died T%d' % died[me]
    print(fn.split('/')[-1], res, 'turns', turn)
    for n in (3, 2):
        if n in snaps: print('   %d left at T%d:' % (n, snaps[n][0]), snaps[n][1])
    # damage split in the duel
    if 2 in snaps:
        dealt = sum(x[4] for x in log if x[1] == nm[me]); taken = sum(x[4] for x in log if x[3] == nm[me])
        print('   duel: we dealt %d, took %d over %d turns' % (dealt, taken, (died.get(me, turn) - snaps[2][0]) + 1))
