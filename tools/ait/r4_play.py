"""r4_play.py <results json> <fight dirs...>: round 4 per-build play of every leek in our saved fights (6 v 6 + turrets),
top entries (score rank <= 20 on that night's results) vs the rest vs us: deaths, death turn, damage on leeks / turret,
heals on allies, shields cast, chip / weapon uses per turn, distance to the enemy turret at turns 5 and 15."""
import json, glob, sys, collections, statistics
res = json.load(open(sys.argv[1])); rows = res.get('rows') or res.get('results') or []
rank = {r['name']: i + 1 for i, r in enumerate(sorted(rows, key=lambda x: -x['score']))}
BUILD = {694: 'mage', 1194: 'agi'}
def build(l): return BUILD.get(l['life'], 'healer' if l.get('weapon') == 60 or l.get('hat') == 30 else 'tank')
S = collections.defaultdict(lambda: collections.defaultdict(list))
for d_ in sys.argv[2:]:
    for p in glob.glob(d_ + '/*.json'):
        ft = json.load(open(p))['fight']; D = ft['data']; A = D['actions']; ent = {l['id']: l for l in D['leeks']}
        tur = {l['team']: l['id'] for l in D['leeks'] if l.get('type') == 2}
        name = {l['id']: l['name'] for l in D['leeks']}
        leeks = [l for l in D['leeks'] if l.get('type') == 0 and not l.get('summon')]
        pos = {l['id']: l.get('cellPos') for l in D['leeks']}
        st = {l['id']: collections.Counter() for l in leeks}; t = 0; cur = None; dead = {}
        dist_at = {}
        def cxy(c): return (c % 18 * 2 if False else c)
        for a in A:
            if a[0] == 6: t = a[1]
            elif a[0] == 7: cur = a[1]
            elif a[0] == 10 and a[1] in pos: pos[a[1]] = a[2]
            elif a[0] == 5: dead.setdefault(a[1], t)
            elif cur in st:
                me = ent[cur]
                if a[0] in (101, 107, 110) and a[1] in ent and ent[a[1]]['team'] != me['team']:
                    st[cur]['turret' if ent[a[1]].get('type') == 2 else 'enemy'] += a[2]
                elif a[0] in (101, 107, 110) and a[1] in ent and a[1] != cur and ent[a[1]]['team'] == me['team']:
                    st[cur]['ff'] += a[2]
                elif a[0] == 103 and a[1] != cur and a[1] in ent and ent[a[1]]['team'] == me['team']:
                    st[cur]['ally_heal'] += a[2]
                elif a[0] in (12, 16): st[cur]['acts'] += 1
            if a[0] == 7 and a[1] in st: st[a[1]]['turns'] += 1
        for l in leeks:
            f = name[l['id']]; g = 'US' if f == 'Brocanteur' else ('top20' if rank.get(f, 999) <= 20 else 'rest')
            c = st[l['id']]; won = ft['winner'] == l['team']
            S[(build(l), g)]['died'].append(1 if l['id'] in dead else 0)
            S[(build(l), g)]['death_t'].append(dead.get(l['id'], 99))
            S[(build(l), g)]['win'].append(1 if won else (0.5 if ft['winner'] == 0 else 0))
            for k in ('enemy', 'turret', 'ff', 'ally_heal'): S[(build(l), g)][k].append(c[k])
            S[(build(l), g)]['acts/turn'].append(c['acts'] / max(1, c['turns']))
for b in ('mage', 'healer', 'tank', 'agi'):
    for g in ('top20', 'rest', 'US'):
        v = S.get((b, g))
        if not v: continue
        n = len(v['died'])
        print('%-6s %-5s n=%3d win %.2f died %.2f med death T %s dmg leeks %5.0f turret %5.0f ally heal %4.0f ff %4.0f acts/turn %.1f' % (
            b, g, n, statistics.mean(v['win']), statistics.mean(v['died']), statistics.median(v['death_t']),
            statistics.mean(v['enemy']), statistics.mean(v['turret']), statistics.mean(v['ally_heal']), statistics.mean(v['ff']), statistics.mean(v['acts/turn'])))
