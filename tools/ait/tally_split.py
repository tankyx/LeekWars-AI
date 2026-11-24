"""tally_split.py <cutoff 'YYYY-MM-DD HH:MM:SS' UTC> <tag> [<tag> ...]: like tally.py, but the fights of each chain are split
by start time: before the cutoff they faced the previous live file, after it the new one (a live upload mid-chain)."""
import os, sys, re, json, calendar, time
from math import comb
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
cut = calendar.timegm(time.strptime(sys.argv[1], '%Y-%m-%d %H:%M:%S'))
def pval(w, n): return sum(comb(n, k) for k in range(w, n + 1)) / 2.0 ** n if n else 1.0
for tag in sys.argv[2:]:
    res = {'before': {1: [0, 0, 0], 2: [0, 0, 0]}, 'after': {1: [0, 0, 0], 2: [0, 0, 0]}}
    for side in (1, 2):
        p = S + '%s_h2h_%d.log' % (tag, side)
        if not os.path.exists(p): continue
        for fid, w in re.findall(r'^fight (\d+) .*?winner (\d)', open(p).read(), re.M):
            q = S + 'r16_%s.json' % fid
            if not os.path.exists(q): continue
            d = json.load(open(q))['fight']['date']
            r = res['before' if d < cut else 'after'][side]
            if w == '0': r[2] += 1
            else: r[0] += int(w) == side; r[1] += 1
    out = []
    for k in ('before', 'after'):
        a, b = res[k][1], res[k][2]; w = a[0] + b[0]; n = a[1] + b[1]; dr = a[2] + b[2]
        out.append('%s: %d of %d%s (team 1: %d/%d, team 2: %d/%d, p %.2f)' % (k, w, n, (' + %d draws' % dr) if dr else '', a[0], a[1], b[0], b[1], pval(w, n)))
    print('%-6s %s' % (tag, ' | '.join(out)))
