import sys, json, glob, collections
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools/ait')
from br_night import leek_rows, dist
d, us = sys.argv[1], sys.argv[2]
G = collections.defaultdict(collections.Counter)
for fn in glob.glob(d + '/*.json'):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: continue
    L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
    rows, _ = leek_rows(dd, {i: l['name'] for i, l in L.items()})
    pl = {r['id']: r['place'] for r in rows}
    cell = {l['id']: l.get('cellPos') for l in dd['leeks']}; dead = set()
    cur = None; ev = None
    def fl():
        if ev is None: return
        g = 'us' if L[ev['who']]['name'] == us else ('p1' if pl[ev['who']] == 1 else ('p2-3' if pl[ev['who']] <= 3 else 'p4+'))
        c = G[g]; c['turns'] += 1; c['no_dmg'] += ev['dmg'] == 0
        c['near_end'] += ev['near']; c['shk'] += ev['shk']
        if ev['dmg'] == 0 and ev['near'] <= 10: c['no_dmg_close'] += 1
        if ev['near'] <= 10: c['close'] += 1
    for a in dd['actions']:
        if a[0] == 7:
            fl(); cur = a[1]; ev = {'who': cur, 'dmg': 0, 'near': 99, 'shk': 0} if cur in L else None
            if ev:
                en = [k for k in L if k != cur and k not in dead]
                ev['near'] = min([dist(cell[cur], cell[k]) for k in en] or [99])
        elif a[0] == 10: cell[a[1]] = a[2]
        elif ev is not None and a[0] == 12 and a[1] in (55, 57): ev['shk'] += 1
        elif ev is not None and a[0] in (101,) and a[1] != ev['who']: ev['dmg'] += a[2]
        elif a[0] == 5:
            dead.add(a[1])
            if ev and a[1] == ev['who']: fl(); ev = None
    fl()
for g in ('us', 'p1', 'p2-3', 'p4+'):
    c = G[g]; t = c['turns']
    print('%-5s turns %5d  no-damage %.0f%%  start within 10: %.0f%%, of those no-damage %.0f%%  slow+tranq/turn %.2f' % (
        g, t, 100 * c['no_dmg'] / t, 100 * c['close'] / t, 100 * c['no_dmg_close'] / max(1, c['close']), c['shk'] / t))
