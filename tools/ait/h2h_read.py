"""h2h_read.py <tag in the candidate's server path> [minutes]: recent 8 v 8 rig fights, candidate vs live, from the saved r16 files."""
import json, glob, os, re, time, sys, collections, statistics as st
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
tag = sys.argv[1]; mins = float(sys.argv[2]) if len(sys.argv) > 2 else 120
W = collections.Counter(); rows = []; opsC = []; opsL = []; cuts = collections.Counter(); errs = 0; sw = 0; wide = 0; over = collections.Counter()
for p in sorted(glob.glob(S + 'r16_*.json')):
    if os.path.getmtime(p) < time.time() - mins * 60: continue
    d = json.load(open(p)); ft = d['fight']; data = ft['data']; logs = d['logs'] or {}
    s = json.dumps(logs)
    # which team runs the candidate: its leeks log V10W lines (wide build) - or use the per-entity logs
    ent_logs = collections.defaultdict(str)
    for farmer, ent in logs.items():
        for k in ent:
            for e in ent[k]:
                if len(e) > 2 and isinstance(e[2], str): ent_logs[e[0]] += e[2] + '\n'
                if len(e) > 4 and e[4] == ['too_much_ops']: ent_logs[e[0]] += 'CUT\n'
    team = {l['id']: l['team'] for l in data['leeks']}
    cand_team = None
    for eid, txt in ent_logs.items():
        if 'V10W T' in txt and eid in team: cand_team = team[eid]; break
    if cand_team is None: continue          # no wide line at all: not a fight of this candidate
    if tag not in s and False: continue
    w = ft['winner']
    res = 'draw' if w in (0, -1, None) else ('cand' if w == cand_team else 'live')
    W[res] += 1
    for eid, txt in ent_logs.items():
        if eid not in team: continue
        o = [int(x) for x in re.findall(r'V10K T\d+ cpu search -?\d+ ms, turn -?\d+ ms, ops (\d+)', txt)]
        side = 'cand' if team[eid] == cand_team else 'live'
        (opsC if side == 'cand' else opsL).extend(o)
        cuts[side] += txt.count('CUT')
        if side == 'cand':
            sw += len(re.findall(r'V10W T[^\n]*-> ', txt)); wide += sum(int(x) for x in re.findall(r'V10W T\d+ stop \d+ wide (\d+)', txt))
    errs += s.count('V10 error') + s.count('multi error') + s.count('summon error') + s.count('bulb error')
    rows.append((os.path.basename(p), res))
n = sum(W.values())
print('fights %d: candidate %d, live %d, draws %d | errors %d | cuts cand %d live %d' % (n, W['cand'], W['live'], W['draw'], errs, cuts['cand'], cuts['live']))
if opsC and opsL:
    q = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))]
    print('turn ops candidate: median %.2fM p90 %.2fM max %.2fM (%d turns) | live: median %.2fM p90 %.2fM max %.2fM (%d turns)' % (
        st.median(opsC) / 1e6, q(opsC, .9) / 1e6, max(opsC) / 1e6, len(opsC), st.median(opsL) / 1e6, q(opsL, .9) / 1e6, max(opsL) / 1e6, len(opsL)))
    print('target switches %d, extra end cells %d' % (sw, wide))
print(' '.join('%s:%s' % (a[4:12], b) for a, b in rows))
