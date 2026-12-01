"""replay.py <out.jsonl> <dir> [<dir>...]: replay round-14 FFA fights into turn-start snapshots.
One JSON line per fight: {fid, src, deathrank{id:rank|None}, snaps:[{turn, kind, killer, alive:{id:[life,pow,pois,cell,kills,killgain]}}]}
kind = 'turn' (at [6,t]) or 'kill' (right after a leek kill, killer = leek owning the killing entity)."""
import sys, json, glob, os
MAP_W = 18
POISON = 13

def process(fn):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: return None
    L = [l for l in dd['leeks'] if not l.get('summon')]
    if len(L) != 10 or any(l.get('level') != 177 or l.get('life') != 1926 for l in L): return None
    ents = {l['id']: l for l in dd['leeks']}
    Lid = {l['id'] for l in L}
    owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in dd['leeks']}
    life = {i: 1926 for i in Lid}; cell = {i: ents[i].get('cellPos') for i in Lid}
    alive_ent = set(ents)  # all entities alive (for power increments)
    pw = {i: 0 for i in ents}; kg = {i: 0 for i in Lid}; nk = {i: 0 for i in Lid}
    eff = {}  # poison effects eid -> [target, value, turns]
    dead_order = []  # list of (victim, block index)
    block = 0; turn = 1; snaps = []
    pois_added = 0; pois_ticked = 0

    def snap(kind, killer=None):
        al = [i for i in Lid if i not in {v for v, _ in dead_order}]
        q = {i: 0 for i in al}
        for e in eff.values():
            if e[0] in q: q[e[0]] += e[1] * max(0, e[2])
        snaps.append(dict(turn=turn, kind=kind, killer=killer,
                          alive={i: [life[i], pw[i], q[i], cell[i], nk[i], kg[i]] for i in al}))

    for a in dd['actions']:
        c = a[0]
        if c == 6:
            turn = a[1]
            for i in alive_ent: pw[i] = pw.get(i, 0) + 2
            snap('turn')
        elif c == 7:
            block += 1
            ent = a[1]
            for e in eff.values():
                if e[0] == ent: e[2] -= 1
        elif c == 9 and len(a) > 2:
            alive_ent.add(a[2]); owner[a[2]] = owner.get(a[1], a[1]); pw[a[2]] = 0
        elif c == 10 and a[1] in cell:
            cell[a[1]] = a[2]
        elif c in (101, 107, 108, 110) and a[1] in life:
            life[a[1]] -= a[2]
            if c == 110: pois_ticked += a[2]
        elif c in (103, 104) and a[1] in life:
            life[a[1]] += a[2]
        elif c == 302 and len(a) > 7 and a[5] == POISON:
            eff[a[2]] = [a[4], a[6], a[7]]; pois_added += a[6] * a[7]
        elif c == 14 and a[1] in eff:
            eff[a[1]][1] = a[2]
        elif c == 303 and a[1] in eff:
            del eff[a[1]]
        elif c == 5:
            v = a[1]; k = a[2] if len(a) > 2 else None
            if k is not None and k != v and (k in ents or k in owner):
                g = (10 if v in Lid else 2) + pw.get(v, 0) // 2
                pw[k] = pw.get(k, 0) + g
                if k in Lid: kg[k] += g
                if v in Lid and owner.get(k) in Lid: nk[owner[k]] += 1
            alive_ent.discard(v)
            if v in Lid:
                dead_order.append((v, block))
                for e in list(eff):
                    if eff[e][0] == v: del eff[e]
                kl = owner.get(k) if k is not None else None
                snap('kill', kl if kl in Lid and kl != v else None)
    # death rank: 0 = first dead; deaths in the same entity-turn block share a rank (tie); alive = None
    rank = {i: None for i in Lid}; r = 0; prev = None
    for idx, (v, b) in enumerate(dead_order):
        if b != prev: r = idx; prev = b
        rank[v] = r
    return dict(fid=f.get('id'), src=fn, rank=rank, snaps=snaps, end_turn=turn, pois=(pois_added, pois_ticked),
                end_life={i: life[i] for i in Lid}, deaths=[v for v, _ in dead_order])

out = open(sys.argv[1], 'w'); n = 0; seen = set()
for d in sys.argv[2:]:
    for fn in sorted(glob.glob(d + '/*.json')):
        r = process(fn)
        if r is None or r['fid'] in seen: continue
        seen.add(r['fid']); out.write(json.dumps(r) + '\n'); n += 1
print('fights', n)
