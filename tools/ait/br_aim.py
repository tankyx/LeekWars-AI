"""br_aim.py <dir> [<dir> ...] [name=<us>]: who do the leeks of a free-for-all aim at? (saved real fights {fight, logs})

For every turn of every leek that is not ours: its living enemies ranked by distance at the start of its turn, and
the ones it damaged during the turn. Prints, by distance rank and by distance, the share of turns on which the enemy
of that rank was hit - the weights for "how much of an enemy's damage lands on us" (others_threat)."""
import os, sys, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ait.br_night import dist
dirs = [x for x in sys.argv[1:] if os.path.isdir(x)]
us = ([x[5:] for x in sys.argv[1:] if x.startswith('name=')] or ['Brocanteur'])[0]
R = collections.defaultdict(lambda: [0, 0, 0]); RD = collections.defaultdict(lambda: [0, 0, 0]); W = [0, 0]; ACT = [0, 0]; nf = 0
BY_ALIVE = collections.defaultdict(lambda: [0, 0])
for D in dirs:
    for fn in sorted(os.listdir(D)):
        if not fn.endswith('.json'): continue
        d = json.load(open(os.path.join(D, fn))); dd = (d.get('fight') or {}).get('data') or {}
        A = dd.get('actions') or []
        if not A: continue
        nf += 1
        L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
        cell = {i: l.get('cellPos') for i, l in L.items()}; life = {i: l['life'] for i, l in L.items()}; died = set()
        cur = None; st = None; hit = collections.Counter()

        def close():
            if st is None: return
            x, ranks = st
            if L[x]['name'] == us or not ranks: return
            ACT[0] += 1; ACT[1] += bool(hit)
            n_alive = len(ranks)
            for r, (dj, j, lj) in enumerate(ranks, 1):
                k = min(r, 5); db = '0-5' if dj <= 5 else ('6-10' if dj <= 10 else ('11-15' if dj <= 15 else '16+'))
                R[k][0] += 1; R[k][1] += j in hit; R[k][2] += hit.get(j, 0)
                RD[(min(r, 3), db)][0] += 1; RD[(min(r, 3), db)][1] += j in hit; RD[(min(r, 3), db)][2] += hit.get(j, 0)
                if r == 1: BY_ALIVE[min(n_alive, 9)][0] += 1; BY_ALIVE[min(n_alive, 9)][1] += j in hit
            reach = [t for t in ranks if t[0] <= 15]
            if len(reach) > 1:
                wk = min(reach, key=lambda t: t[2]); W[0] += 1; W[1] += wk[1] in hit
        for a in A:
            c = a[0]
            if c == 7:
                close(); cur = a[1]; hit = collections.Counter(); st = None
                if cur in L and cur not in died and cell.get(cur) is not None:
                    st = (cur, sorted((dist(cell[cur], cell[j]), j, life[j]) for j in L if j != cur and j not in died and cell.get(j) is not None))
            elif c == 10 and a[1] in cell: cell[a[1]] = a[2]
            elif c == 12 and a[1] == 37 and cur in cell: cell[cur] = a[2]
            elif c == 12 and a[1] == 39 and cur in cell:
                t = [j for j in L if j != cur and j not in died and cell.get(j) == a[2]]
                if t: cell[cur], cell[t[0]] = cell[t[0]], cell[cur]
            elif c == 101 and a[1] in L:
                life[a[1]] -= a[2]
                if cur in L and a[1] != cur: hit[a[1]] += a[2]
            elif c in (107, 110) and a[1] in L: life[a[1]] -= a[2]
            elif c in (103, 104) and a[1] in L: life[a[1]] += a[2]
            elif c == 5 and a[1] in L: died.add(a[1]); cell[a[1]] = None
        close()
print('%d fights, %d turns of other leeks, a hit on some enemy in %.0f%% of them' % (nf, ACT[0], 100.0 * ACT[1] / max(1, ACT[0])))
print('by distance rank of the enemy (1 = nearest at the start of the turn):')
for k in sorted(R):
    n, h, dmg = R[k]; print('   rank %s%-2s %6d turns, hit on %5.1f%%, damage per turn %6.0f, per hit %5.0f' % (k, '+' if k == 5 else '', n, 100.0 * h / max(1, n), dmg / max(1, n), dmg / max(1, h)))
print('by rank and distance:')
for r in (1, 2, 3):
    print('   rank %d%s: ' % (r, '+' if r == 3 else '') + '  '.join('%s: %4.1f%% (%d)' % (db, 100.0 * RD[(r, db)][1] / max(1, RD[(r, db)][0]), RD[(r, db)][0]) for db in ('0-5', '6-10', '11-15', '16+')))
print('nearest enemy hit, by enemies alive: ' + '  '.join('%d: %.0f%%' % (k, 100.0 * v[1] / max(1, v[0])) for k, v in sorted(BY_ALIVE.items())))
print('weakest enemy within 15 cells hit (2+ in reach): %.1f%% of %d turns' % (100.0 * W[1] / max(1, W[0]), W[0]))
