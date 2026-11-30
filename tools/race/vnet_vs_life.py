"""vnet_vs_life.py <glob of fight files> [limit]: AUC of the live value model vs the life lead on replayed 1v1 fights."""
import sys, os, json, gzip, glob, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import phase0
value, nmu = phase0.load_vnet()
fs = sorted(glob.glob(sys.argv[1])); random.Random(1).shuffle(fs); fs = fs[:int(sys.argv[2]) if len(sys.argv) > 2 else 600]
rows = []; lv = []
for p in fs:
    try:
        f = json.load(gzip.open(p, 'rt')) if p.endswith('.gz') else json.load(open(p))
        f = f.get('fight', f) if 'data' not in f else f
        if f.get('type') not in (0, None):
            continue
        ss = phase0.replay(f)
    except Exception:
        continue
    for s in ss[::2]:
        A, B = s['A'], s['B']
        q = lambda S: sum(t * min(n, 64) for t, n in S['psn'])
        rows.append(dict(y=s['y'], T=s['T'], vnet=value(s['x'][:nmu]), frac=s['hpa'] - s['hpb'],
                         raw=(A['life'] - q(A)) - (B['life'] - q(B)), lvl=(A.get('lvl') or 0)))
print('fights', len(fs), 'positions', len(rows), 'draw share %.2f' % (sum(r['y'] == 0.5 for r in rows) / max(1, len(rows))))
for lo, hi in ((0, 99), (1, 3), (4, 8), (9, 15), (16, 99)):
    R = [r for r in rows if lo <= r['T'] <= hi]
    print('T%d-%d n %6d  vnet %.3f  life frac %.3f  life lead-poison %.3f' % (lo, hi, len(R), phase0.auc([(r['vnet'], r['y']) for r in R]),
          phase0.auc([(r['frac'], r['y']) for r in R]), phase0.auc([(r['raw'], r['y']) for r in R])))
