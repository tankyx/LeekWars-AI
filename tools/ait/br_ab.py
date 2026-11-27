"""br_ab.py: local free-for-all fights (battle royale, one team per leek) on a tournament template.

  br_ab.py <template file> <fights> <parallel> <out dir> <ai>[:<count>] [<ai>[:<count>] ...] [seed0=N]

The counts must add up to the number of leeks in a fight (default 10; one count may be left out: it takes the rest).
Every fight shuffles who plays which AI. Fights are saved in <out dir>/<i>.json ({seed, ai: {leek id: label}, winner,
leeks, actions, logs}); read them again with `br_ab.py read <out dir>`. Per AI: wins, draws (alive at the turn limit,
no winner), mean place (1 = last alive; leeks alive at the end share the top places), turn of death, damage dealt /
taken, kills, items used per leek-fight.

Needs the local generator patch that reads `type` from the scenario (type 3: random start cells, +2 power a turn to
every entity, +10 power and half the victim's power to a killer). Local operation counts are not the server's."""
import os, sys, json, random, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import kit_audit as ka
from concurrent.futures import ProcessPoolExecutor

N_LEEKS = int(os.environ.get('BR_LEEKS', 10))


def scenario(L, ais, seed):
    ents = []
    for k, ai in enumerate(ais):
        ents.append([{
            'id': k, 'ai': ai, 'name': 'L%d' % k, 'type': 1, 'farmer': k + 1, 'team': k + 1,
            'level': L.get('level', 301), 'life': L['life'], 'cores': L.get('cores', 10), 'ram': L.get('ram', 10),
            'tp': L['tp'], 'mp': L['mp'], 'strength': L.get('strength', 0), 'magic': L.get('magic', 0),
            'agility': L.get('agility', 0), 'wisdom': L.get('wisdom', 0), 'resistance': L.get('resistance', 0),
            'science': L.get('science', 0), 'frequency': L.get('frequency', 100),
            'weapons': L.get('weapons', []), 'chips': L.get('chips', [])}])
    return {'type': 3, 'farmers': [{'id': k + 1, 'name': 'F%d' % k, 'country': 'fr'} for k in range(len(ais))],
            'teams': [{'id': k + 1, 'name': 'T%d' % k} for k in range(len(ais))], 'entities': ents, 'random_seed': seed,
            'max_turns': 64, 'max_operations_per_entity': int(os.environ.get('BR_OPS', L.get('cores', 10) * 1000000))}


def run(job):
    sc, i, out, labels = job
    r = ka.one_fight((sc, i))
    if 'error' not in r:
        json.dump({'i': i, 'seed': sc['random_seed'], 'ai': labels, 'winner': r['winner'], 'leeks': r['leeks'],
                   'actions': r['actions'], 'logs': r.get('logs'), 'turns': r.get('turns')}, open('%s/%d.json' % (out, i), 'w'))
        r = {'ok': 1}
    return r


def read(out, by_tpl=None):
    S = collections.defaultdict(collections.Counter); U = collections.Counter(); nf = 0; turns = []
    for f in sorted(os.listdir(out)):
        if not re.match(r'\d+\.json$', f):
            continue
        d = json.load(open(os.path.join(out, f))); nf += 1; turns.append(d.get('turns') or 0)
        lab = {int(k): v for k, v in d['ai'].items()}
        L = {l['id']: l for l in d['leeks']}
        owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in d['leeks']}
        cur = None; turn = 1; dead = []; died = {}; dealt = collections.Counter(); taken = collections.Counter(); kills = collections.Counter()
        for a in d['actions']:
            c = a[0]
            if c == 6: turn = a[1]
            elif c == 7: cur = a[1]
            elif c in (101, 107, 110) and a[1] in lab:
                taken[a[1]] += a[2]
                src = owner.get(cur)
                if c == 101 and src in lab and src != a[1]:
                    dealt[src] += a[2]
            elif c == 5 and a[1] in lab:
                dead.append(a[1]); died[a[1]] = turn
                k = owner.get(a[2]) if len(a) > 2 else None
                if k in lab and k != a[1]:
                    kills[k] += 1
        alive = [i for i in lab if i not in died]
        place = {i: (len(alive) + 1) / 2.0 for i in alive}
        for n, i in enumerate(dead):
            place[i] = len(lab) - n
        logs = d.get('logs') or {}
        for i, la in lab.items():
            s = S[la]; s['n'] += 1; s['place'] += place[i]; s['dealt'] += dealt[i]; s['taken'] += taken[i]; s['kills'] += kills[i]
            s['win'] += (len(alive) == 1 and i in alive); s['draw'] += (len(alive) > 1 and i in alive)
            s['top3'] += place[i] <= 3
            if i in died: s['dead'] += 1; s['death_turn'] += died[i]
            lg = json.dumps(logs.get(str(i), logs.get(i, '')))
            s['errors'] += lg.count('V10 error'); s['fallback'] += lg.count('fallback')
        if by_tpl:
            u, _, _ = ka.count_uses(d, by_tpl, build=lab)
            U.update(u)
    print('%d fights, mean turns %.1f' % (nf, sum(turns) / max(1, len(turns))))
    print('%-28s %5s %5s %5s %6s %6s %6s %7s %7s %6s %6s' % ('AI', 'leeks', 'win%', 'draw%', 'top3%', 'place', 'death', 'dealt', 'taken', 'kills', 'errors'))
    for la, s in sorted(S.items()):
        n = s['n']
        print('%-28s %5d %5.1f %5.1f %6.1f %6.2f %6.1f %7.0f %7.0f %6.2f %6d' % (la[-28:], n, 100.0 * s['win'] / n, 100.0 * s['draw'] / n, 100.0 * s['top3'] / n,
              s['place'] / n, s['death_turn'] / max(1, s['dead']), s['dealt'] / n, s['taken'] / n, s['kills'] / n, s['errors']))
    if by_tpl:
        names = sorted({k[1] for k in U})
        print('uses per leek-fight:')
        for la in sorted(S):
            print('  %-26s %s' % (la[-26:], '  '.join('%s %.1f' % (n, U[(la, n)] / S[la]['n']) for n in names if U[(la, n)])))
    return S


if __name__ == '__main__':
    data_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait', 'data_all.json')
    items = ka.item_table(ka.load_data(data_f))
    by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v['name'] for v in items.values()}
    if sys.argv[1] == 'read':
        read(sys.argv[2], by_tpl); raise SystemExit
    tplf, n, par, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    g = json.load(open(tplf)); t = g.get('tournament', g); tpl = t.get('template') or t; L = tpl['leeks'][0]
    seed0 = 4242; spec = []
    for a in sys.argv[5:]:
        if a.startswith('seed0='): seed0 = int(a[6:]); continue
        p, _, c = a.partition(':'); spec.append([p, int(c) if c else None])
    rest = N_LEEKS - sum(c for _, c in spec if c)
    for s in spec:
        if s[1] is None: s[1] = rest
    assert sum(c for _, c in spec) == N_LEEKS, spec
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(seed0); jobs = []
    done = {int(f[:-5]) for f in os.listdir(out) if re.match(r'\d+\.json$', f)}
    for i in range(n):
        ais = [p for p, c in spec for _ in range(c)]; rnd.shuffle(ais); seed = rnd.randint(1, 2 ** 31 - 1)
        if i not in done:
            jobs.append((scenario(L, ais, seed), i, out, {k: a for k, a in enumerate(ais)}))
    errs = 0
    with ProcessPoolExecutor(max_workers=par) as ex:
        for r in ex.map(run, jobs):
            if 'error' in r:
                errs += 1; print('fight error:', r['error'][:300], flush=True)
    print('ran %d fights, %d errors' % (len(jobs), errs))
    read(out, by_tpl)
