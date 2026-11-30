"""pool.py <candidate> [options]: play a candidate AI against the opponent pool on a tournament template (server test fights).

The pool = kit-agnostic style bots (V10/ab/pool_bot.py: idle, buffer, rusher, sniper, kiter, turtle) + past versions
(--vs, server paths or scratch tags). Every opponent plays --n fights with the candidate as team 1 and --n as team 2,
two rigs at a time (more fights started together = watchdog cuts). Prints score / W-D-L / deaths per opponent and
appends one JSON line to data/ait/pool/results.jsonl.

  <candidate>       a local .py (uploaded minified to the scratch file v10_chk_<tag>) or a server path (10.0/...)
  --tag T           scratch tag for a local candidate (default: file name)
  --template F      template file in data/ait (default get_12_n2.json), --type N scenario type (0 solo, 1 team...)
  --copies x        AIT_COPIES (x = one leek of each template build a side)
  --styles a,b      bots to play (default all six), --vs p1,p2 past versions (scratch tag or server path)
  --n N             fights per side (default 8)
  --reuse           don't upload: the bots / clones are already on the server (an interleaved A/B, round after round)
  --clones F:ids    clone bots of real opponents (STYLE='clone', P from tools/ait/clone_prof.py output F), ids = farmer
                    ids or 'top<K>' (the K best-ranked with >= 3 fights); each row shows the real score vs that farmer

    python3 tools/ait/pool.py V10/ab/ait_r6k.py --vs r6j,r6base --n 8
"""
import argparse, json, os, re, subprocess, sys, time, collections, threading
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
STYLES = ['idle', 'buffer', 'rusher', 'sniper', 'kiter', 'turtle', 'field']
OUT = os.path.join(ROOT, 'data', 'ait', 'pool')


def srv(p):
    return p if p.startswith('10.0/') else '10.0/V10/v10_chk_%s.py' % p


def upload(local, tag):
    for k in range(6):          # the API rate-limits writes (10 a window)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'up.py'), local, tag], cwd=ROOT, capture_output=True, text=True)
        line = (r.stdout.strip().splitlines() or [''])[-1]
        if 'read-back ok' in line or 'rate_limit' not in line + r.stderr:
            break
        time.sleep(5 * (k + 1))
    if 'read-back ok' not in line:
        sys.exit('upload %s failed: %s %s' % (tag, line, r.stderr[-300:]))
    return srv(tag)


def bots(styles, clones=None, reuse=False):
    if reuse:
        return dict([(s, srv('pool_%s' % s)) for s in styles] + [('c%s' % fm, srv('pool_c%s' % fm)) for fm in (clones or {})])
    src = open(os.path.join(ROOT, 'V10', 'ab', 'pool_bot.py')).read()
    assert src.startswith("STYLE = 'rusher'\nP = {}\n")
    out = {}
    for s in styles:
        p = os.path.join(OUT, 'pool_%s.py' % s)
        open(p, 'w').write("STYLE = '%s'\n" % s + src.split('\n', 1)[1])
        out[s] = upload(p, 'pool_%s' % s)
    for fm, P in (clones or {}).items():
        p = os.path.join(OUT, 'pool_c%s.py' % fm)
        open(p, 'w').write("STYLE = 'clone'\nP = %r\n" % (P,) + src.split('\n', 2)[2])
        out['c%s' % fm] = upload(p, 'pool_c%s' % fm)
    return out


def clone_set(arg):
    f, ids = arg.split(':')
    prof = json.load(open(f))
    if ids.startswith('top'):
        k = int(ids[3:])
        ids = [fm for fm, v in sorted(prof.items(), key=lambda x: x[1]['rank'] or 999) if v['n'] >= 3][:k]
    else:
        ids = ids.split(',')
    return {fm: prof[fm]['P'] for fm in ids}, prof


def rig(a, b, n, out, env):
    with open(out, 'w') as fh:
        subprocess.run([sys.executable, '-u', os.path.join(HERE, 'srv_test16.py'), a, str(n), 'mirror', b, str(env['STYPE'])],
                       cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=dict(os.environ, AIT_DIR='data/ait/',
                       AIT_TEMPLATE=env['TPL'], AIT_COPIES=env['COPIES']))


def parse(path, cand_team):
    r = collections.Counter()
    for line in open(path):
        m = re.match(r'fight (\d+) .*winner (\d) turns (\d+) \| V10 errors (\d+) \| cuts (\d+) \| other errors (\d+)', line)
        if not m:
            continue
        w = int(m.group(2)); r['n'] += 1; r['turns'] += int(m.group(3))
        r['D' if w == 0 else 'W' if w == cand_team else 'L'] += 1
        r['err'] += int(m.group(4)); r['cuts'] += int(m.group(5)); r['oerr'] += int(m.group(6))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cand'); ap.add_argument('--tag'); ap.add_argument('--template', default='get_12_n2.json')
    ap.add_argument('--type', type=int, default=0); ap.add_argument('--copies', default='x')
    ap.add_argument('--styles', default=','.join(STYLES)); ap.add_argument('--vs', default='')
    ap.add_argument('--n', type=int, default=8); ap.add_argument('--clones', default='')
    ap.add_argument('--reuse', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.cand.startswith('10.0/'):
        cand = a.cand; tag = a.tag or os.path.basename(a.cand).replace('v10_chk_', '').replace('.py', '')
    else:
        tag = a.tag or re.sub(r'[^a-z0-9_]', '', os.path.basename(a.cand).replace('.py', '').replace('ait_', '').lower())
        cand = upload(a.cand, tag)
    clones, prof = clone_set(a.clones) if a.clones else ({}, {})
    opp = bots([s for s in a.styles.split(',') if s], clones, a.reuse)
    for v in [x for x in a.vs.split(',') if x]:
        opp[os.path.basename(v).replace('v10_chk_', '').replace('.py', '')] = srv(v)
    env = dict(STYPE=a.type, TPL=a.template, COPIES=a.copies)
    stamp = time.strftime('%m%d_%H%M', time.gmtime())
    jobs = []
    for name, p in opp.items():
        jobs.append((name, 1, cand, p, os.path.join(OUT, '%s_%s_%s_a.txt' % (stamp, tag, name))))
        jobs.append((name, 2, p, cand, os.path.join(OUT, '%s_%s_%s_b.txt' % (stamp, tag, name))))
    for i in range(0, len(jobs), 2):          # two rigs at a time
        th = [threading.Thread(target=rig, args=(j[2], j[3], a.n, j[4], env)) for j in jobs[i:i + 2]]
        [t.start() for t in th]; [t.join() for t in th]
    res = collections.defaultdict(collections.Counter)
    for name, team, _, _, out in jobs:
        res[name].update(parse(out, team))
    tot = collections.Counter(); rows = {}
    print('%s (%s) on %s type %d, %d a side' % (tag, cand, a.template, a.type, a.n))
    for name in opp:
        r = res[name]; n = r['n'] or 1; sc = (r['W'] + 0.5 * r['D']) / n
        rows[name] = dict(n=r['n'], W=r['W'], D=r['D'], L=r['L'], score=round(sc, 3), err=r['err'], cuts=r['cuts'], opp_err=r['oerr'])
        tot.update(r)
        real = ''
        if name[1:] in clones:
            v = prof[name[1:]]; rows[name]['real'] = round((v['W'] + 0.5 * v['D']) / max(1, v['n']), 3)
            real = ' | real %d-%d-%d %.2f (%s #%s)' % (v['W'], v['D'], v['L'], rows[name]['real'], v['name'], v['rank'])
        print('  %-10s %2d fights  %2d-%2d-%2d  score %.2f  turns %.1f  errors %d cuts %d (opponent errors %d)%s' % (
            name, r['n'], r['W'], r['D'], r['L'], sc, r['turns'] / n, r['err'], r['cuts'], r['oerr'], real))
    bot_sc = [rows[s]['score'] for s in opp if s in STYLES]
    print('  bots mean score %.3f | all %d fights %d-%d-%d' % (sum(bot_sc) / max(1, len(bot_sc)), tot['n'], tot['W'], tot['D'], tot['L']))
    cl = [rows[s] for s in opp if s[1:] in clones]
    if cl:
        w = [prof[s[1:]]['n'] for s in opp if s[1:] in clones]
        print('  clones mean score %.3f (real %.3f, weighted by real fights %.3f vs %.3f)' % (
            sum(r['score'] for r in cl) / len(cl), sum(r['real'] for r in cl) / len(cl),
            sum(r['score'] * k for r, k in zip(cl, w)) / sum(w), sum(r['real'] * k for r, k in zip(cl, w)) / sum(w)))
    with open(os.path.join(OUT, 'results.jsonl'), 'a') as fh:
        fh.write(json.dumps(dict(at=stamp, tag=tag, cand=cand, template=a.template, type=a.type, n=a.n, rows=rows)) + '\n')


if __name__ == '__main__':
    main()
