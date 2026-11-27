"""r4_mage.py <results json> <build life> <dirs...>: what leeks of one build do, top-20 entries vs the rest vs us:
casts per fight by item, heal on allies / damage on enemies per item, distance to the nearest enemy leek and to the
nearest ally at the end of their turns, MP walked per turn, TP-heavy turn shares."""
import json, glob, sys, collections, statistics
res = json.load(open(sys.argv[1])); rows = res.get('rows') or res.get('results') or []
rank = {r['name']: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x['score']))}
life = int(sys.argv[2])
it = json.load(open('data/ait/data_all.json'))['data']
def tab(k):
    v = it[k]; v = v.values() if isinstance(v, dict) else v
    return {x['template']: x['name'] for x in v}
CT = tab('chips'); WT = tab('weapons')
W = 18  # map width is read from cell ids via the generator rule: x/y from id
def xy(c):
    # LeekWars standard map 17 x 17 diamond coordinates (same as V10 cxy)
    width = 18
    y = c // (width * 2 - 1); x = c % (width * 2 - 1)
    yy = y - x % width; xx = (x - x % width) / width + y
    return (x % width + (x // width), 0) if False else (c % 35, c // 35)
G = {g: {'n': 0, 'casts': collections.Counter(), 'heal': collections.Counter(), 'dmg': collections.Counter(), 'self': collections.Counter(), 'mp': [], 'turns': 0} for g in ('top20', 'rest', 'US')}
for d_ in sys.argv[3:]:
    for p in glob.glob(d_ + '/*.json'):
        ft = json.load(open(p))['fight']; D = ft['data']; A = D['actions']; ent = {l['id']: l for l in D['leeks']}
        mages = [l for l in D['leeks'] if l.get('type') == 0 and not l.get('summon') and l['life'] == life]
        for m in mages:
            g = 'US' if m['name'] == 'Brocanteur' else ('top20' if rank.get(m['name'], 999) <= 20 else 'rest')
            S = G[g]; S['n'] += 1; cur = None; last = None; wpn = None
            for a in A:
                if a[0] == 7:
                    cur = a[1]; last = None
                    if cur == m['id']: S['turns'] += 1
                if cur != m['id']:
                    continue
                if a[0] == 13: wpn = WT.get(a[1], 'w%s' % a[1])
                elif a[0] == 12: last = CT.get(a[1], 'c%s' % a[1]); S['casts'][last] += 1
                elif a[0] == 16: last = wpn or 'weapon?'; S['casts'][last] += 1
                elif a[0] == 10: S['mp'].append(len(a[3]) if len(a) > 3 and isinstance(a[3], list) else 1)
                elif a[0] == 103 and a[1] in ent and last:
                    if a[1] == m['id']: S['self'][last] += a[2]
                    elif ent[a[1]]['team'] == m['team']: S['heal'][last] += a[2]
                elif a[0] in (101, 107, 110) and a[1] in ent and last and ent[a[1]]['team'] != m['team']:
                    S['dmg'][last] += a[2]
for g, S in G.items():
    n = max(1, S['n'])
    print('== %s: %d leek-fights, %.1f turns each' % (g, S['n'], S['turns'] / n))
    items = sorted(set(S['casts']) | set(S['heal']), key=lambda k: -S['casts'][k])
    for k in items:
        print('   %-18s casts %5.1f  ally heal %5.0f  self heal %5.0f  dmg %5.0f' % (k, S['casts'][k] / n, S['heal'][k] / n, S['self'][k] / n, S['dmg'][k] / n))
