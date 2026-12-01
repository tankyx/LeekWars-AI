"""duelpow.py <dir> <us>: power (BR rule: +2 a turn, kill = 10 / 2 bulb + half the victim's) and life at the duel start."""
import sys, json, glob, collections
d, us = sys.argv[1], sys.argv[2]
rows = []
for fn in sorted(glob.glob(d + '/*.json')):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: continue
    ents = {l['id']: l for l in dd['leeks']}
    L = {i for i, l in ents.items() if not l.get('summon')}
    nm = {i: l.get('name') for i, l in ents.items()}
    alive = set(i for i in ents if not ents[i].get('summon')); pw = collections.Counter(); life = {i: ents[i]['life'] for i in L}
    kills = collections.Counter(); duel = None; snap = None
    for a in dd['actions']:
        c = a[0]
        if c == 6:
            for i in alive: pw[i] += 2
        elif c == 9 and len(a) > 2:      # summon: [9, caster, summon id, cell]
            alive.add(a[2])
        elif c in (101, 107, 110, 108) and a[1] in life: life[a[1]] -= a[2]
        elif c in (103, 104) and a[1] in life: life[a[1]] += a[2]
        elif c == 5:
            v = a[1]; k = a[2] if len(a) > 2 else None
            if k is not None and k in ents and k != v:
                pw[k] += (2 if ents.get(v, {}).get('summon') or v not in L else 10) + pw[v] // 2
                if v in L: kills[ents[k].get('owner') if ents[k].get('summon') else k] += 1
            alive.discard(v)
            leeks = [i for i in L if i in alive]
            if len(leeks) == 2 and duel is None:
                duel = tuple(leeks); snap = {i: (life[i], pw[i], kills[i]) for i in duel}
    if duel is None: continue
    end = [i for i in L if i in alive]
    for k in duel:
        o = [x for x in duel if x != k][0]
        res = 'draw' if len(end) == 2 else ('win' if k in end else 'loss')
        rows.append(dict(us=nm[k] == us, res=res, life=snap[k][0] - snap[o][0], pow=snap[k][1] - snap[o][1], mypow=snap[k][1], kills=snap[k][2]))
def s(rs, lab):
    n = len(rs)
    if not n: print(lab, 0); return
    print('%-34s n %4d  win %3.0f%%' % (lab, n, 100 * sum(r['res'] == 'win' for r in rs) / n))
O = [r for r in rows if not r['us']]; U = [r for r in rows if r['us']]
for lab, f in (('life ahead', lambda r: r['life'] > 0), ('life behind', lambda r: r['life'] <= 0),
               ('power ahead', lambda r: r['pow'] > 0), ('power behind', lambda r: r['pow'] < 0),
               ('power +20 or more', lambda r: r['pow'] >= 20), ('life ahead, power behind 20+', lambda r: r['life'] > 0 and r['pow'] <= -20),
               ('life behind, power ahead 20+', lambda r: r['life'] <= 0 and r['pow'] >= 20)):
    s([r for r in O if f(r)], 'field: ' + lab); s([r for r in U if f(r)], '   us: ' + lab)
print('us power diff at duel start:', sorted(r['pow'] for r in U))
print('field mean |power diff|:', sum(abs(r['pow']) for r in O) / max(1, len(O)))
