"""tally.py <tag> [<tag> ...]: server rig results of candidate chains (ait/<tag>_h2h_{1,2}.log): wins per side, cuts, errors."""
import sys, re, json, glob, os
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
from math import comb
def pval(w, n):   # one-sided: P(X >= w) under p = 0.5
    return sum(comb(n, k) for k in range(w, n + 1)) / 2.0 ** n if n else 1.0
for tag in sys.argv[1:]:
    out = []; tot_w = tot_n = 0; draws = 0; cuts = 0; errs = 0; fids = []
    for side in (1, 2):
        p = S + '%s_h2h_%d.log' % (tag, side)
        if not os.path.exists(p): out.append('side %d: -' % side); continue
        txt = open(p).read()
        ws = [int(x) for x in re.findall(r'^fight \d+ .*?winner (\d)', txt, re.M)]
        fids += [int(x) for x in re.findall(r'^fight (\d+) ', txt, re.M)]
        w = sum(1 for x in ws if x == side); dr = sum(1 for x in ws if x == 0)
        out.append('as team %d: %d of %d' % (side, w, len(ws) - dr)); tot_w += w; tot_n += len(ws) - dr; draws += dr
        cuts += sum(int(x) for x in re.findall(r'\| cuts (\d+)', txt)); errs += sum(int(x) for x in re.findall(r'V10 errors (\d+)', txt))
    extra = 0
    for f in fids:
        q = S + 'r16_%d.json' % f
        if os.path.exists(q):
            s = open(q).read(); extra += s.count('ally error') + s.count('multi error') + s.count('air error')
    print('%-8s %s | total %d of %d%s (p %.2f) | cuts %d | errors %d (+%d ally / multi / air)' % (tag, ' | '.join(out), tot_w, tot_n, (' + %d draws' % draws) if draws else '', pval(tot_w, tot_n), cuts, errs, extra))
