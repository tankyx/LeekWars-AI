"""r5_stats.py <results json> <label>=<dir>[,<dir>] ... [--items]: round 5 (4 v 4, one AI per side) hard stats.

Per fight: result, turns. Per team (us per label vs the top-20 farmers' teams in the same fights):
damage the team took by kind (direct 101, nova 107, poison 110, return 108), heals, summons.
Per build (by life: 0 poisoner 1493, 1 science 1777, 2 light healer 1417, 3 main healer 1921): direct damage on enemy
leeks / bulbs, heal on allies / self / enemies, friendly fire, damage taken, turns alive, died; with --items the casts
per fight of every item. Poison lands on the victim's turn, so it is counted per team, not per build."""
import json, glob, sys, collections, statistics
ME = 18035
res = json.load(open(sys.argv[1])); rows = res.get('rows') or res.get('results') or []
rank = {r['farmer']: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x['score']))}
items = '--items' in sys.argv
it = json.load(open('data/ait/data_all.json'))['data']
def tab(k):
    v = it[k]; v = v.values() if isinstance(v, dict) else v
    return {x['template']: x['name'] for x in v}
CT = tab('chips'); WT = tab('weapons')
BUILD = {1493: 0, 1777: 1, 1417: 2, 1921: 3}
KEYS = ('dmg_leeks', 'dmg_bulbs', 'heal_allies', 'heal_self', 'heal_enemies', 'ff', 'taken', 'turns_alive', 'died')
TK = ('dealt_direct', 'dealt_nova', 'dealt_poison', 'taken_direct', 'taken_nova', 'taken_poison', 'healed', 'summons', 'turns')
B = collections.defaultdict(lambda: collections.defaultdict(list))      # (build, label) -> key -> values
T = collections.defaultdict(lambda: collections.defaultdict(list))      # label -> team key -> values
C = collections.defaultdict(collections.Counter); NC = collections.Counter()   # (build, label) -> item casts
R = collections.defaultdict(collections.Counter)
seen = set()
for arg in [a for a in sys.argv[2:] if '=' in a]:
    label, dirs = arg.split('=', 1)
    for d_ in dirs.split(','):
        for p in sorted(glob.glob(d_ + '/*.json')):
            ft = json.load(open(p))['fight']; D = ft['data']; A = D['actions']; ent = {l['id']: l for l in D['leeks']}
            leeks = [l for l in D['leeks'] if not l.get('summon')]
            us = [l for l in leeks if l.get('farmer') == ME]
            if not us:
                continue
            team = us[0]['team']; turns = max([a[1] for a in A if a[0] == 6] or [0])
            w = ft.get('winner'); R[label]['W' if w == team else ('D' if w == 0 else 'L')] += 1
            st = {l['id']: collections.Counter() for l in leeks}
            cast = {l['id']: collections.Counter() for l in leeks}
            tm = {1: collections.Counter(), 2: collections.Counter()}
            cur = None; dead = set(); held = {}
            for a in A:
                c = a[0]
                if c == 7:
                    cur = a[1]
                    if cur in st and cur not in dead:
                        st[cur]['turns_alive'] += 1
                elif c == 5:
                    dead.add(a[1])
                elif c == 13 and cur is not None:
                    held[cur] = a[1]
                elif c == 12 and cur in cast:
                    cast[cur][CT.get(a[1], 'chip%d' % a[1])] += 1
                elif c == 16 and cur in cast:
                    cast[cur][WT.get(held.get(cur), 'w%s' % held.get(cur))] += 1
                elif c == 9 and cur in ent:           # summon
                    tm[ent[cur]['team']]['summons'] += 1
                if c in (101, 107, 110, 108) and a[1] in ent:
                    v = ent[a[1]]
                    if not v.get('summon'):
                        tm[v['team']][{101: 'direct', 107: 'nova', 110: 'poison', 108: 'return'}[c]] += a[2]
                    if a[1] in st:
                        st[a[1]]['taken'] += a[2]
                    if c in (101, 107) and cur in st and a[1] != cur:
                        if v['team'] != ent[cur]['team']:
                            st[cur]['dmg_bulbs' if v.get('summon') else 'dmg_leeks'] += a[2]
                        else:
                            st[cur]['ff'] += a[2]
                elif c == 103 and a[1] in ent and cur in st:
                    tm[ent[a[1]]['team']]['healed'] += a[2]
                    st[cur]['heal_self' if a[1] == cur else ('heal_allies' if ent[a[1]]['team'] == ent[cur]['team'] else 'heal_enemies')] += a[2]
            for side in (1, 2):
                f = [l['farmer'] for l in leeks if l['team'] == side][0]
                lab = label if f == ME else ('top20' if rank.get(f, 999) <= 20 else None)
                if lab is None or (lab == 'top20' and (ft['id'], side) in seen):
                    continue
                seen.add((ft['id'], side))
                tm[side]['turns'] = turns
                row = {'healed': tm[side]['healed'], 'summons': tm[side]['summons'], 'turns': turns}
                for k in ('direct', 'nova', 'poison'):
                    row['dealt_' + k] = tm[3 - side][k]; row['taken_' + k] = tm[side][k]
                for k in TK:
                    T[lab][k].append(row[k])
                for l in leeks:
                    if l['team'] != side:
                        continue
                    b = BUILD.get(l['life'], -1); st[l['id']]['died'] = 1 if l['id'] in dead else 0
                    for k in KEYS:
                        B[(b, lab)][k].append(st[l['id']][k])
                    C[(b, lab)].update(cast[l['id']]); NC[(b, lab)] += 1
labels = ['top20'] + [a.split('=')[0] for a in sys.argv[2:] if '=' in a]
def cell(v, k=None):
    n = len(v); m = statistics.mean(v); se = (statistics.stdev(v) / n ** 0.5) if n > 1 else 0
    return ('%5.2f(%4.2f)' % (m, se)) if k == 'died' else ('%6.0f(%5.0f)' % (m, se))
for lab in labels[1:]:
    print('%s: %s' % (lab, dict(R[lab])))
print('== team per fight: damage dealt to / taken by leeks by kind, heals received, summons cast')
print('%-8s %3s ' % ('', 'n') + ' '.join('%13s' % k for k in TK))
for lab in labels:
    if T.get(lab):
        print('%-8s %3d ' % (lab, len(T[lab]['turns'])) + ' '.join(cell(T[lab][k]) for k in TK))
for b in (0, 1, 2, 3):
    print('== build %d' % b)
    print('%-8s %3s ' % ('', 'n') + ' '.join('%13s' % k for k in KEYS))
    for lab in labels:
        v = B.get((b, lab))
        if v:
            print('%-8s %3d ' % (lab, len(v['died'])) + ' '.join(cell(v[k], k) for k in KEYS))
    if items:
        for lab in labels:
            n = NC[(b, lab)]
            if n:
                print('   %-6s casts/f: %s' % (lab, ', '.join('%s %.1f' % (x, y / n) for x, y in C[(b, lab)].most_common(16))))
