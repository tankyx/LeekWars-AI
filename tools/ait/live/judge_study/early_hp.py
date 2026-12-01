"""early_hp.py: HP-equivalent of distance features while 10-7 alive (raw-unit logistic on a 120k-pair sample)."""
import sys, random
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from analyze import load, pairs, logit_fit
random.seed(2)
F = load(sys.argv[1]) + load(sys.argv[2])
rows = [([fi['life'] - fj['life'], fi['dn'] - fj['dn'], fi['n10'] - fj['n10']], y) for fx, s, fi, fj, y, n in pairs(F) if n >= 7 and random.random() < 0.15]
w = logit_fit([[x[0] / 100, x[1], x[2]] for x, _ in rows], [y for _, y in rows])
print(len(rows), 'coef per 100 HP %.3f, per cell to nearest %.3f, per enemy within 10 %.3f' % tuple(w))
print('HP-equivalent: 1 cell farther from nearest = %.0f HP; 1 fewer enemy within 10 = %.0f HP' % (100 * w[1] / w[0], -100 * w[2] / w[0]))
