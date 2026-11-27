"""r4_stats.py <results json> <label>=<dir>[,<dir>] ...: round 4 hard stats of OUR leek per build and file version
(damage on enemy leeks / turret / summons, heal on allies / self, damage taken, friendly fire, turns alive, death
rate), next to the top-20 entries' leeks of the same build over all the given fights. Means per leek-fight; the
spread (sd/sqrt(n)) follows each mean in brackets."""
import json, glob, sys, collections, statistics
res = json.load(open(sys.argv[1])); rows = res.get('rows') or res.get('results') or []
rank = {r['name']: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x['score']))}
BUILD = {694: 'mage', 1194: 'agi'}
def build(l): return BUILD.get(l['life'], 'healer' if l.get('weapon') == 60 or l.get('hat') == 30 else 'tank')
KEYS = ('dmg_leeks', 'dmg_turret', 'dmg_bulbs', 'heal_allies', 'heal_self', 'taken', 'ff', 'turns_alive', 'died')
S = collections.defaultdict(lambda: collections.defaultdict(list)); seen = set()
for arg in sys.argv[2:]:
    label, dirs = arg.split('=', 1)
    for d_ in dirs.split(','):
        for p in glob.glob(d_ + '/*.json'):
            ft = json.load(open(p))['fight']; D = ft['data']; A = D['actions']; ent = {l['id']: l for l in D['leeks']}
            leeks = [l for l in D['leeks'] if l.get('type') == 0 and not l.get('summon')]
            st = {l['id']: collections.Counter() for l in leeks}; cur = None; dead = set()
            for a in A:
                if a[0] == 7:
                    cur = a[1]
                    if cur in st and cur not in dead: st[cur]['turns_alive'] += 1
                elif a[0] == 5: dead.add(a[1])
                elif a[0] in (101, 107, 110) and a[1] in st: st[a[1]]['taken'] += a[2]
                if cur in st and a[0] in (101, 107, 110) and a[1] in ent and a[1] != cur:
                    t = ent[a[1]]
                    if t['team'] != ent[cur]['team']:
                        st[cur]['dmg_turret' if t.get('type') == 2 else ('dmg_bulbs' if t.get('summon') else 'dmg_leeks')] += a[2]
                    else:
                        st[cur]['ff'] += a[2]
                elif cur in st and a[0] == 103 and a[1] in ent:
                    st[cur]['heal_self' if a[1] == cur else ('heal_allies' if ent[a[1]]['team'] == ent[cur]['team'] else 'heal_enemies')] += a[2]
            for l in leeks:
                st[l['id']]['died'] = 1 if l['id'] in dead else 0
                b = build(l)
                if l['name'] == 'Brocanteur':
                    for k in KEYS: S[(b, label)][k].append(st[l['id']][k])
                elif rank.get(l['name'], 999) <= 20 and (ft['id'], l['id']) not in seen:
                    seen.add((ft['id'], l['id']))
                    for k in KEYS: S[(b, 'top20')][k].append(st[l['id']][k])
labels = ['top20'] + [a.split('=')[0] for a in sys.argv[2:]]
for b in ('mage', 'healer', 'tank', 'agi'):
    print('== %s' % b)
    print('%-8s %3s ' % ('', 'n') + ' '.join('%13s' % k for k in KEYS))
    for lab in labels:
        v = S.get((b, lab))
        if not v: continue
        n = len(v['died'])
        cells = []
        for k in KEYS:
            m = statistics.mean(v[k]); se = (statistics.stdev(v[k]) / n ** 0.5) if n > 1 else 0
            cells.append(('%6.2f' % m if k == 'died' else '%6.0f' % m) + '(%5.0f)' % se if k != 'died' else '%6.2f(%5.2f)' % (m, se))
        print('%-8s %3d ' % (lab, n) + ' '.join(cells))
