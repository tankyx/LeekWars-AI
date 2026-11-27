"""team_ab.py: local team fights between two AI files on a tournament template.
  team_ab.py ab <ai A> <ai B> <template> <fights> [copies] [parallel]    A on one side, B on the other, sides swapped every fight
  team_ab.py equiv <ai A> <ai B> <template> <fights> [copies] [parallel] same seeds, all leeks on A then all on B: identical actions?"""
import os
import sys, json, random, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import kit_audit as ka
from concurrent.futures import ProcessPoolExecutor
mode, A, B, tplf, n = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
copies = int(sys.argv[6]) if len(sys.argv) > 6 else 1; par = int(sys.argv[7]) if len(sys.argv) > 7 else 2
g = json.load(open(tplf)); t = g.get('tournament', g); tpl = t.get('template') or t
rnd = random.Random(int(sys.argv[8]) if len(sys.argv) > 8 else 4242)
seeds = [rnd.randint(1, 2 ** 31 - 1) for _ in range(n)]
def sc(seed, a1, a2):
    s = ka.scenario(tpl, a1, copies, seed)
    for e in s['entities'][1]: e['ai'] = a2
    return s
if mode == 'equiv':
    jobs = [(sc(s, A, A), i) for i, s in enumerate(seeds)] + [(sc(s, B, B), i) for i, s in enumerate(seeds)]
    with ProcessPoolExecutor(max_workers=par) as ex: res = list(ex.map(ka.one_fight, jobs))
    same = 0
    for i in range(n):
        ra, rb = res[i], res[n + i]
        ok = 'error' not in ra and 'error' not in rb and ra['actions'] == rb['actions']
        same += ok
        if not ok:
            la = ra.get('actions') or []; lb = rb.get('actions') or []
            k = next((j for j in range(min(len(la), len(lb))) if la[j] != lb[j]), min(len(la), len(lb)))
            print('seed %d differs at action %d of %d / %d: %s | %s %s' % (seeds[i], k, len(la), len(lb), la[k:k + 2], lb[k:k + 2], ra.get('error', '') or rb.get('error', '')))
    print('identical fights: %d of %d' % (same, n))
else:
    jobs = [(sc(s, A, B) if i % 2 == 0 else sc(s, B, A), i) for i, s in enumerate(seeds)]
    with ProcessPoolExecutor(max_workers=par) as ex: res = list(ex.map(ka.one_fight, jobs))
    w = collections.Counter(); errs = collections.Counter(); wl = collections.Counter(); turns = []
    for i, r in enumerate(res):
        if 'error' in r: w['error'] += 1; print('error', r['error'][:200]); continue
        a_team = 0 if i % 2 == 0 else 1
        w['A' if r['winner'] == a_team else ('B' if r['winner'] in (0, 1) else 'draw')] += 1
        s = json.dumps(r.get('logs')); turns.append(r.get('turns') or 0)
        for k in ('V10 error', 'V10 multi error', 'summon error', 'bulb error', 'fallback'): errs[k] += s.count(k)
        wl['wide lines'] += len(re.findall(r'V10W T', s)); wl['target switches'] += len(re.findall(r'V10W T[^"]*-> ', s))
        wl['wide cells'] += sum(int(x) for x in re.findall(r'V10W T\d+ stop \d+ wide (\d+)', s)); wl['plan lines'] += len(re.findall(r'V10 T\d+ V=', s))
    print('A = %s, B = %s, %d a side' % (A, B, copies * len(tpl['leeks'])))
    print('A wins %d, B wins %d, draws %d, errors %d | mean turns %.1f | log errors %s | %s' % (w['A'], w['B'], w['draw'], w['error'], sum(turns) / max(1, len(turns)), dict(errs), dict(wl)))
if mode == 'ab':
    import os
    os.makedirs(S_OUT := (os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')) + 'tab_last', exist_ok=True)
    for i, r in enumerate(res):
        if 'error' not in r: json.dump({'i': i, 'seed': seeds[i], 'a_team': 0 if i % 2 == 0 else 1, 'logs': r.get('logs'), 'winner': r.get('winner'), 'leeks': r['leeks'], 'actions': r.get('actions')}, open(S_OUT + '/%d.json' % i, 'w'))
