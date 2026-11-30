"""antidote_use.py <dir> [limit]: when a main leek starts its turn with an antidote ready and poison queued on it, how
often does it cast the antidote that turn? By queued poison (value x turns left), all players and the top-20."""
import sys, os, json, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dall = json.load(open(os.path.join(ROOT, 'data', 'lw_data_all.json')))['data']
CT = {c['template']: c for c in dall['chips'].values()}
ANTI = next(c for c in dall['chips'].values() if c['name'] == 'antidote'); CD = ANTI['cooldown']; AID = ANTI['id']
D = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else 0
res = json.load(open(os.path.join(ROOT, 'data', 'ait', 'results_13_3_all.json')))['rows']
TOP = {r['farmer'] for r in res if r.get('position', 999) <= 20}
B = ((0, 1), (1, 150), (150, 300), (300, 500), (500, 800), (800, 10 ** 9))
cnt = {g: collections.defaultdict(lambda: [0, 0]) for g in ('all', 'top20')}
fs = sorted(os.listdir(D)); fs = fs[:lim] if lim else fs
for fn in fs:
    A = json.load(open(os.path.join(D, fn)))['data']; L = A['leeks']
    mains = {l['id']: l for l in L if not l.get('summon') and AID in ((l.get('equipment') or {}).get('chips') or [])}
    psn = {i: {} for i in mains}; last = {i: -99 for i in mains}; turn = 0; cur = None; open_ = None
    def close():
        if open_ is not None:
            i, q, cast = open_
            b = next(k for k, (lo, hi) in enumerate(B) if lo <= q < hi)
            for g in ('all',) + (('top20',) if mains[i].get('farmer') in TOP else ()):
                cnt[g][b][0] += 1; cnt[g][b][1] += cast
    for a in A['actions']:
        k = a[0]
        if k == 6:
            turn = a[1]
        elif k == 7:
            close(); open_ = None; cur = a[1]
            if cur in mains and turn - last[cur] >= CD:
                q = sum(v * t for v, t in psn[cur].values())
                open_ = [cur, q, 0]
        elif k == 12 and cur in mains and CT.get(a[1], {}).get('name') == 'antidote':
            last[cur] = turn
            if open_ is not None and open_[0] == cur:
                open_[2] = 1
            psn[cur] = {}
        elif k == 302 and len(a) > 7 and a[5] == 13 and a[4] in mains:
            psn[a[4]][a[2]] = [a[6] or 0, max(1, a[7] or 1)]
        elif k == 303 and len(a) > 1:
            for i in mains:
                psn[i].pop(a[1], None)
        elif k == 307 and len(a) > 1 and a[1] in mains:
            psn[a[1]] = {}
        elif k == 110 and len(a) > 1 and a[1] in mains:
            for e in list(psn[a[1]]):
                psn[a[1]][e][1] -= 1
                if psn[a[1]][e][1] <= 0:
                    psn[a[1]].pop(e)
    close()
print('antidote cooldown %d; turn starts with the antidote ready, by poison queued on the leek' % CD)
for g in ('all', 'top20'):
    print(g + ':', '  '.join('%s-%s: %d/%d = %.0f%%' % (lo, hi if hi < 10 ** 9 else '', c[1], c[0], 100.0 * c[1] / max(1, c[0]))
                             for (lo, hi), c in ((B[b], cnt[g][b]) for b in range(len(B)))))
