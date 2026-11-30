"""lifecheck.py <dir> [limit]: AUC of life-based position scores on replayed fights (fast, no race)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import phase0
D = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else 0
fs = sorted(os.listdir(D)); fs = fs[:lim] if lim else fs
rows = []
def q(S): return sum(t * min(n, 64) for t, n in S['psn'])
def sh(S): return sum(x[0] for x in S['abs'])
for fn in fs:
    try:
        f = json.load(open(os.path.join(D, fn))); ss = phase0.replay(f)
    except Exception:
        continue
    for s in ss[::2]:
        A, B = s['A'], s['B']
        fa, fb = A['life'] / A['max'], B['life'] / B['max']
        ra = A['life'] / 2497.0; rb = B['life'] / 2497.0
        pa = max(0.0, A['life'] - q(A)) / A['max']; pb = max(0.0, B['life'] - q(B)) / B['max']
        ta = max(0.0, A['life'] - q(A) + sh(A)) / A['max']; tb = max(0.0, B['life'] - q(B) + sh(B)) / B['max']
        rows.append(dict(y=s['y'], T=s['T'], frac=fa - fb, raw=A['life'] - B['life'], ratio=fa / (fa + fb + 1e-9),
                         poison=pa - pb, poison_sh=ta - tb))
for k in ('frac', 'raw', 'ratio', 'poison', 'poison_sh'):
    print('%-10s all %.3f | T4-8 %.3f | T9-15 %.3f | T16+ %.3f' % (k, phase0.auc([(r[k], r['y']) for r in rows]),
          *[phase0.auc([(r[k], r['y']) for r in rows if lo <= r['T'] <= hi]) for lo, hi in ((4, 8), (9, 15), (16, 99))]))
