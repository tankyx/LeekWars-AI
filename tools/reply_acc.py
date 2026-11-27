"""reply_acc.py <dump dir> <arm stem> [<arm stem> ...]: accuracy of the enemy-reply prediction in local solo fights.

Needs REPLY_LOG=True builds and LW_DUMP_FULL dumps. Per our turn T: predicted reply damage (log 'V10R T<T> ... dmg X')
vs damage our leek (entity 0) really took from the end of our turn T to the start of our turn T+1 (direct 101, nova
107, return 108, poison 110). Per arm: mean predicted / real, mean error, share of turns under-predicted by > 500,
deaths the turn after a prediction that said we survive; plus the fight hard stats (result, damage dealt / taken,
turns). Arms are matched by the longest file-name prefix (lad_main_so_ is a prefix of lad_main_soL_ etc.)."""
import json, glob, os, re, sys, statistics, collections
d_, arms = sys.argv[1], sys.argv[2:]
R = collections.defaultdict(lambda: collections.defaultdict(list))
for p in sorted(glob.glob(d_ + '/*.json')):
    b = os.path.basename(p)
    arm = max([x for x in arms if b.startswith(x + '_')], key=len, default=None)
    if arm is None:
        continue
    r = json.load(open(p)); F = r.get('fight') or {}
    A = F.get('actions') or (F.get('data') or {}).get('actions') or []
    if not A:
        continue
    pred = {}
    # the reply the search scored the chosen plan with ('reply=' on the V10 plan line); the V10R diagnostic runs after
    # the search, on what is left of the budget, so its options can be cut (REPLY_LOG builds only)
    pat = r'V10R T(\d+) .*? dmg (-?[\d.]+)' if os.environ.get('REPLY_SRC') == 'diag' else r'V10 T(\d+) V=[^"\\]*? reply=(-?[\d.]+)'
    for m in re.finditer(pat, json.dumps(r.get('logs'))):
        pred[int(m.group(1))] = float(m.group(2))
    # damage taken by entity 0 between our turn T and our turn T+1
    taken = collections.Counter(); our_t = 0; dealt = 0; died_at = None; cur = None
    for a in A:
        c = a[0]
        if c == 7:
            cur = a[1]
            if cur == 0:
                our_t += 1
        elif c in (101, 107, 108, 110) and a[1] == 0:
            taken[our_t] += a[2]
        elif c in (101, 107) and a[1] != 0 and cur == 0:
            dealt += a[2]
        elif c == 5 and a[1] == 0 and died_at is None:
            died_at = our_t
    w = r.get('winner')
    S = R[arm]
    S['win'].append(1 if w == 0 else 0); S['dealt'].append(dealt); S['taken'].append(sum(taken.values()))
    S['turns'].append(our_t)
    for t, pv in pred.items():
        # taken[t] includes our own turn t (returns, self damage) and the enemy turn after it
        real = taken.get(t, 0)
        S['pred'].append(pv); S['real'].append(real); S['err'].append(pv - real)
        S['under500'].append(1 if real - pv > 500 else 0)
        if died_at == t:
            S['death_after'].append(1)
    S['deaths'].append(1 if died_at is not None else 0)
K = ('win', 'dealt', 'taken', 'turns', 'deaths')
for arm in arms:
    S = R[arm]
    if not S['win']:
        continue
    n = len(S['win'])
    f = lambda k: '%.2f' % statistics.mean(S[k]) if k in ('win', 'deaths') else '%.0f' % statistics.mean(S[k])
    se = lambda k: statistics.stdev(S[k]) / len(S[k]) ** 0.5 if len(S[k]) > 1 else 0
    print('== %s: %d fights | %s' % (arm, n, ' '.join('%s %s(%.0f)' % (k, f(k), se(k)) if k not in ('win', 'deaths')
                                                          else '%s %s' % (k, f(k)) for k in K)))
    if S['pred']:
        print('   reply turns %d: predicted %.0f real %.0f | mean error %.0f (se %.0f) | |err| %.0f | under by >500: %.1f%% | deaths after it: %d' % (
            len(S['pred']), statistics.mean(S['pred']), statistics.mean(S['real']), statistics.mean(S['err']), se('err'),
            statistics.mean(abs(x) for x in S['err']), 100 * statistics.mean(S['under500']), len(S['death_after'])))
