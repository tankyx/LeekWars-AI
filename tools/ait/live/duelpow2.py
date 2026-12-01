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
        rows.append(dict(ml=snap[k][0], ol=snap[o][0], mp=snap[k][1], op=snap[o][1], us=nm[k] == us, res=res, life=snap[k][0] - snap[o][0], pow=snap[k][1] - snap[o][1], mypow=snap[k][1], kills=snap[k][2]))

R=[r for r in rows if r['res']!='draw']
def acc(f):
    ok=sum((f(r)>0)==(r['res']=='win') for r in R if f(r)!=0); n=sum(1 for r in R if f(r)!=0); return ok/n, n
print('life only      ', acc(lambda r: r['ml']-r['ol']))
print('power only     ', acc(lambda r: r['mp']-r['op']))
for k in (0.5,1.0,1.5,2.0):
    print('life x (1+%.1f p/100)' % k, acc(lambda r,k=k: r['ml']*(1+k*r['mp']/100)-r['ol']*(1+k*r['op']/100)))
