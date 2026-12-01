"""analyze.py <w1.jsonl> <w2.jsonl>: pairwise placement accuracy of position judges at turn-start snapshots,
kill-value fit, poison and distance checks. Ties in the predictor score 0.5; pairs with equal final place skipped."""
import sys, json, math, collections, random
MAP_W = 18
def cell_xy(cid):
    row, xr = divmod(cid, 2 * MAP_W - 1); y = row - xr % MAP_W
    return (cid - (MAP_W - 1) * y) // MAP_W, y
def dist(a, b):
    if a is None or b is None: return 99
    xa, ya = cell_xy(a); xb, yb = cell_xy(b); return abs(xa - xb) + abs(ya - yb)
CENTER = 306

def load(fn):
    return [json.loads(l) for l in open(fn)]

def nb(n): return '10-7' if n >= 7 else '6-4' if n >= 4 else str(n)
def tb(t): return '2-5' if t <= 5 else '6-10' if t <= 10 else '11-20' if t <= 20 else '21-30' if t <= 30 else '31+'

def feats(s, i, al):
    life, p, q, c, nk, kg = al[i]
    en = [al[j][3] for j in al if j != i]
    ds = [dist(c, e) for e in en]
    return dict(life=life, pow=p, pois=q, eff=max(0, life - q), dn=min(ds) if ds else 99,
                n10=sum(d <= 10 for d in ds), cen=dist(c, CENTER), kg=kg, nk=nk, base=p - kg)

PRED = {'life': lambda f: f['life'], 'power': lambda f: f['pow']}
for k in (0.5, 1, 1.5, 2, 3):
    PRED['life*(1+%gp)' % k] = (lambda k: lambda f: f['life'] * (1 + k * f['pow'] / 100))(k)
PRED['eff*(1+1p)'] = lambda f: f['eff'] * (1 + f['pow'] / 100)
PRED['eff*(1+2p)'] = lambda f: f['eff'] * (1 + 2 * f['pow'] / 100)
PRED['eff (life-pois)'] = lambda f: f['eff']
PRED['far from nearest'] = lambda f: f['dn']
PRED['few within 10'] = lambda f: -f['n10']
PRED['far from center'] = lambda f: f['cen']
MAIN = ['life', 'power', 'life*(1+0.5p)', 'life*(1+1p)', 'life*(1+1.5p)', 'life*(1+2p)', 'life*(1+3p)', 'eff (life-pois)', 'eff*(1+1p)', 'eff*(1+2p)']

def pairs(F, kind='turn'):
    """yield (fight idx, snap, fi, fj, y) with y = 1 if i finishes higher than j."""
    for fx, f in enumerate(F):
        rank = {int(k): (999 if v is None else v) for k, v in f['rank'].items()}
        for s in f['snaps']:
            if s['kind'] != kind or len(s['alive']) < 2: continue
            al = {int(k): v for k, v in s['alive'].items()}
            ids = sorted(al); fe = {i: feats(s, i, al) for i in ids}
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    i, j = ids[a], ids[b]
                    if rank[i] == rank[j]: continue
                    if kind == 'kill' and s['killer'] not in (i, j): continue
                    yield fx, s, fe[i], fe[j], 1 if rank[i] > rank[j] else 0, len(ids)

def accuracy(F, label):
    acc = collections.defaultdict(lambda: [0.0, 0, 0])   # (group, pred) -> [correct, n, ties]
    for fx, s, fi, fj, y, n in pairs(F):
        for g in ('all', 'n ' + nb(n), 't ' + tb(s['turn'])):
            for name, P in PRED.items():
                a, b = P(fi), P(fj); r = acc[(g, name)]
                r[1] += 1
                if a == b: r[0] += 0.5; r[2] += 1
                elif (a > b) == (y == 1): r[0] += 1
    groups = ['all'] + ['n ' + x for x in ('10-7', '6-4', '3', '2')] + ['t ' + x for x in ('2-5', '6-10', '11-20', '21-30', '31+')]
    print('\n== pairwise placement accuracy, %s (%d fights); ties=0.5, cell = acc%% (tie%%)' % (label, len(F)))
    names = MAIN + ['far from nearest', 'few within 10', 'far from center']
    print('%-18s' % 'pred' + ''.join('%13s' % g for g in groups))
    print('%-18s' % 'pairs' + ''.join('%13d' % acc[(g, 'life')][1] for g in groups))
    for nm in names:
        print('%-18s' % nm + ''.join('%7.1f (%3.0f)' % (100 * acc[(g, nm)][0] / max(1, acc[(g, nm)][1]), 100 * acc[(g, nm)][2] / max(1, acc[(g, nm)][1])) for g in groups))

def logit_fit(X, Y, iters=25, l2=1e-6):
    d = len(X[0]); w = [0.0] * d
    for _ in range(iters):
        g = [0.0] * d; H = [[0.0] * d for _ in range(d)]
        for x, y in zip(X, Y):
            z = sum(wi * xi for wi, xi in zip(w, x)); z = max(-30, min(30, z)); p = 1 / (1 + math.exp(-z))
            for a in range(d):
                g[a] += (y - p) * x[a]
                for b in range(d): H[a][b] += p * (1 - p) * x[a] * x[b]
        for a in range(d): H[a][a] += l2; g[a] -= l2 * w[a]
        # solve H dw = g (gauss)
        M = [H[a][:] + [g[a]] for a in range(d)]
        for c in range(d):
            piv = max(range(c, d), key=lambda r: abs(M[r][c])); M[c], M[piv] = M[piv], M[c]
            for r in range(d):
                if r != c and M[c][c] != 0:
                    fct = M[r][c] / M[c][c]; M[r] = [M[r][k] - fct * M[c][k] for k in range(d + 1)]
        dw = [M[a][d] / M[a][a] for a in range(d)]
        w = [wi + dwi for wi, dwi in zip(w, dw)]
        if max(abs(x) for x in dw) < 1e-7: break
    return w

def ll(X, Y, w):
    s = 0
    for x, y in zip(X, Y):
        z = sum(a * b for a, b in zip(w, x)); z = max(-30, min(30, z)); p = 1 / (1 + math.exp(-z))
        s += math.log(p if y else 1 - p)
    return s / len(Y)

def killfit(F, label, kind):
    """features: x1 = ln(life_i/life_j); x2 = ln((1+p_i/100)/(1+p_j/100)); x3 = (kg_i-kg_j)/100 ; x4 = kills diff."""
    rows = []
    for fx, s, fi, fj, y, n in pairs(F, kind):
        li, lj = max(1, fi['life']), max(1, fj['life'])
        rows.append((fx, [math.log(li / lj), math.log((1 + fi['pow'] / 100) / (1 + fj['pow'] / 100)),
                          math.log((1 + fi['base'] / 100) / (1 + fj['base'] / 100)), fi['nk'] - fj['nk'],
                          (fi['kg'] - fj['kg']) / 100, n, s['turn']], y))
    if not rows: return
    print('\n== kill value, %s, %s snapshots: %d pairs' % (label, kind, len(rows)))
    X = [r[1] for r in rows]; Y = [r[2] for r in rows]
    for nm, cols in (('life only', [0]), ('life + ln(1+p/100)', [0, 1]), ('life + ln(1+p) + kills', [0, 1, 3])):
        Xs = [[x[c] for c in cols] for x in X]; w = logit_fit(Xs, Y)
        # fold spread
        folds = []
        for k in range(5):
            idx = [i for i, r in enumerate(rows) if r[0] % 5 != k]
            folds.append(logit_fit([Xs[i] for i in idx], [Y[i] for i in idx]))
        extra = ''
        if len(cols) >= 2:
            rat = [fw[1] / fw[0] for fw in folds]
            extra = '  power exponent / life exponent = %.2f (5-fold range %.2f..%.2f)' % (w[1] / w[0], min(rat), max(rat))
        print('  %-26s w=%s LL=%.4f%s' % (nm, ['%.3f' % v for v in w], ll(Xs, Y, w), extra))
    # grid: score = life * (1 + (base + c*kg)/100), pairwise accuracy
    print('  grid c (kill gain multiplier), score = life*(1+(turnpower + c*killgain)/100): accuracy')
    out = []
    for c in (0, 0.5, 1, 1.5, 2, 3, 4, 6):
        ok = 0
        for x, y in zip(X, Y):
            pass
        out.append(c)
    return rows

def grid(F, label, kind):
    res = collections.defaultdict(lambda: [0.0, 0])
    for fx, s, fi, fj, y, n in pairs(F, kind):
        for c in (0, 0.5, 1, 1.5, 2, 3, 4, 6, 10):
            a = fi['life'] * (1 + (fi['base'] + c * fi['kg']) / 100); b = fj['life'] * (1 + (fj['base'] + c * fj['kg']) / 100)
            for g in ('all', nb(n)):
                r = res[(g, c)]; r[1] += 1
                r[0] += 0.5 if a == b else ((a > b) == (y == 1))
    print('\n== grid on kill-gain multiplier c, %s, %s snapshots (score = life*(1+(2/turn + c*killgain)/100))' % (label, kind))
    for g in ('all', '10-7', '6-4', '3', '2'):
        if res[(g, 0)][1]:
            print('  %-5s n=%7d ' % (g, res[(g, 0)][1]) + ' '.join('c%g:%.1f' % (c, 100 * res[(g, c)][0] / res[(g, c)][1]) for c in (0, 0.5, 1, 1.5, 2, 3, 4, 6, 10)))

if __name__ == '__main__':
    W1, W2 = load(sys.argv[1]), load(sys.argv[2])
    sets = (('warmup1', W1), ('warmup2', W2), ('pooled', W1 + W2))
    for lab, F in sets: accuracy(F, lab)
    for lab, F in sets:
        grid(F, lab, 'turn'); grid(F, lab, 'kill')
    for lab, F in sets:
        killfit(F, lab, 'turn'); killfit(F, lab, 'kill')
