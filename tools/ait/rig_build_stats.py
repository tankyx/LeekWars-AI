"""rig_build_stats.py <build life> <rig txt> ...: per AI file in server-rig fights (srv_test16.py output + saved
r16_<id>.json), what the leeks of one build (by life) do: casts by item, heal on allies / self, damage on enemy
leeks / turret, damage taken, turns alive. Per leek-fight."""
import json, os, re, sys, collections
it = json.load(open('data/ait/data_all.json'))['data']
def tab(k):
    v = it[k]; v = v.values() if isinstance(v, dict) else v
    return {x['template']: x['name'] for x in v}
CT = tab('chips'); WT = tab('weapons'); life = int(sys.argv[1])
G = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); N = collections.Counter()
for txt in sys.argv[2:]:
    d_ = os.path.dirname(txt); s = open(txt).read()
    m = re.search(r'team 1 \((\S+)\) alive at end: \d+ \| team 2 \((\S+)\)', s)
    if not m: continue
    files = {1: m.group(1), 2: m.group(2)}
    for fid in re.findall(r'^fight (\d+)', s, re.M):
        p = os.path.join(d_, 'r16_%s.json' % fid)
        if not os.path.exists(p): continue
        D = json.load(open(p))['fight']['data']; ent = {l['id']: l for l in D['leeks']}
        for mg in [l for l in D['leeks'] if l.get('type') == 0 and not l.get('summon') and l['life'] == life]:
            f = files[mg['team']]; N[f] += 1; S = G[f]; cur = None; last = None; wpn = None
            for a in D['actions']:
                if a[0] == 7: cur = a[1]; last = None; S['x']['turns'] += cur == mg['id']
                if a[0] in (101, 107, 110) and a[1] == mg['id']: S['x']['taken'] += a[2]
                if cur != mg['id']: continue
                if a[0] == 13: wpn = WT.get(a[1], 'w%s' % a[1])
                elif a[0] == 12: last = CT.get(a[1], 'c%s' % a[1]); S['casts'][last] += 1
                elif a[0] == 16: last = wpn or 'weapon'; S['casts'][last] += 1
                elif a[0] == 103 and a[1] in ent:
                    S['x']['heal_self' if a[1] == mg['id'] else ('heal_allies' if ent[a[1]]['team'] == mg['team'] else 'heal_enemies')] += a[2]
                elif a[0] in (101, 107, 110) and a[1] in ent and ent[a[1]]['team'] != mg['team']:
                    S['x']['dmg_turret' if ent[a[1]].get('type') == 2 else 'dmg_leeks'] += a[2]
for f in G:
    n = N[f]; S = G[f]
    print('== %s: %d leek-fights | %s' % (f, n, ' '.join('%s %.0f' % (k, v / n) for k, v in sorted(S['x'].items()))))
    print('   casts: ' + ', '.join('%s %.1f' % (k, v / n) for k, v in S['casts'].most_common()))
