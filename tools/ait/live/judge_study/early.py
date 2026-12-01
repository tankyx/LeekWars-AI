"""early.py <w1.jsonl> <w2.jsonl>: what predicts placement while 10-7 leeks are alive (life barely differs, power equal).
Pairwise accuracy of single features, and a logistic fit on standardized feature differences."""
import sys, collections, random
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from analyze import load, pairs, logit_fit, ll, nb
random.seed(1)
FE = ['life', 'eff', 'dn', 'n10', 'cen', 'kg']
def run(F, lab):
    rows = []
    for fx, s, fi, fj, y, n in pairs(F):
        if n < 7: continue
        rows.append(([fi[k] - fj[k] for k in FE], y, s['turn'], fi['life'] == fj['life']))
    print('\n== early phase (10-7 alive), %s: %d pairs' % (lab, len(rows)))
    for tl, sel in (('all', lambda r: True), ('turn<=4', lambda r: r[2] <= 4), ('turn 5-10', lambda r: 5 <= r[2] <= 10), ('turn>10', lambda r: r[2] > 10),
                    ('life tied', lambda r: r[3])):
        R = [r for r in rows if sel(r)]
        if not R: continue
        line = '  %-10s n=%7d ' % (tl, len(R))
        for k, sign in (('life', 1), ('dn', 1), ('n10', -1), ('cen', 1)):
            ix = FE.index(k); ok = 0.0
            for x, y, *_ in R:
                v = sign * x[ix]; ok += 0.5 if v == 0 else ((v > 0) == (y == 1))
            line += ' %s%s:%.1f' % ('+' if sign > 0 else '-', k, 100 * ok / len(R))
        print(line)
    sub = rows if len(rows) < 150000 else random.sample(rows, 150000)
    sd = [max(1e-9, (sum(r[0][c] ** 2 for r in sub) / len(sub)) ** .5) for c in range(len(FE))]
    for cols in ([0], [0, 2, 3, 4], [2, 3, 4]):
        X = [[r[0][c] / sd[c] for c in cols] for r in sub]; Y = [r[1] for r in sub]
        w = logit_fit(X, Y)
        acc = sum(((sum(a * b for a, b in zip(w, x)) > 0) == (y == 1)) for x, y in zip(X, Y)) / len(Y)
        print('  logit on %-22s std-coefs %s  acc %.1f  LL %.4f' % ([FE[c] for c in cols], ['%.3f' % v for v in w], 100 * acc, ll(X, Y, w)))
W1, W2 = load(sys.argv[1]), load(sys.argv[2])
for lab, F in (('warmup1', W1), ('warmup2', W2), ('pooled', W1 + W2)): run(F, lab)
