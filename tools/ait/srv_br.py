"""srv_br.py <template file> <fights> <out dir> <server ai path>[:<count>] ... [seed0=N]: free-for-all test fights on prod.

Ten test leeks with the template's build go into a test scenario of type 3 (battle royale: all in team 1, one team per
leek in the fight), each with its own AI file - e.g. the live tournament file against scratch uploads
(tools/ait/up.py <file> <tag> -> 10.0/V10/v10_chk_<tag>.py). Real engine, real operation counts, free. Fights are
saved in <out dir>/<i>.json in the format of br_ab.py: read with `br_ab.py read <dir>` / `br_night.py dir <dir>`.
The counts must add up to 10 (one may be left out: it takes the rest). Run it detached; `kill <pid>` cleans up (test
leeks and scenario deleted), `kill -9` leaves the test leeks <prefix>0..9 and a scenario r3<digits> on the account."""
import os, sys, json, time, re, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession

tplf, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
seed0 = 4242; spec = []
for a in sys.argv[4:]:
    if a.startswith('seed0='): seed0 = int(a[6:]); continue
    p, _, c = a.rpartition(':') if re.search(r':\d+$', a) else (a, '', '')
    spec.append([p, int(c) if c else None])
rest = 10 - sum(c for _, c in spec if c)
for s in spec:
    if s[1] is None: s[1] = rest
assert sum(c for _, c in spec) == 10, spec
g = json.load(open(tplf)); t = g.get('tournament', g); L = (t.get('template') or t)['leeks'][0]
os.makedirs(out, exist_ok=True)
lw = LWSession('main'); rnd = random.Random(seed0); made = []
import signal
signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))      # a plain kill still runs the clean-up below
PFX = os.environ.get('BR_PREFIX', 'f')      # test leek names <prefix>0..9: another prefix for a second run at the same time


def mk(name):
    lid = lw.post('/test-leek/new', name=name).get('id')
    if not lid:
        return None
    made.append(lid)
    data = dict(name=name, level=L['level'], life=L['life'], strength=L['strength'], wisdom=L['wisdom'], agility=L['agility'],
                resistance=L['resistance'], science=L['science'], magic=L['magic'], frequency=L['frequency'], tp=L['tp'], mp=L['mp'],
                chips=L['chips'], weapons=L['weapons'], cores=L['cores'], ram=L['ram'], skin=1, hat=None)
    r = lw.post('/test-leek/update', id=lid, data=json.dumps(data))
    if isinstance(r, dict) and r.get('error'):
        print('update', name, str(r)[:200])
    return lid


try:
    leeks = [mk('%s%d' % (PFX, k)) for k in range(10)]
    print('test leeks', leeks, flush=True)
    assert all(leeks)
    done = {int(f[:-5]) for f in os.listdir(out) if re.match(r'\d+\.json$', f)}
    for i in range(n):
        ais = [p for p, c in spec for _ in range(c)]; rnd.shuffle(ais)
        if i in done:
            continue
        sid = lw.post('/test-scenario/new', name='r3%d' % (int(time.time()) % 100000)).get('id')
        try:
            lw.post('/test-scenario/update', id=sid, data=json.dumps({'type': 3, 'map': None, 'ai': ais[0]}))
            for lid, ai in zip(leeks, ais):
                r = lw.post('/test-scenario/add-leek', scenario_id=sid, leek=lid, team=0, ai=ai)
                if isinstance(r, dict) and r.get('error'):
                    print('add', str(r)[:150])
            r = lw.post('/ai/test-scenario', scenario_id=sid, ai_id=ais[0]); fid = r.get('fight')
            if not fid:
                print('start refused', str(r)[:200], flush=True); time.sleep(20); continue
            ft = {}
            for _ in range(240):
                time.sleep(4); ft = lw.get('/fight/get/%d' % fid); ft = ft.get('fight', ft)
                if ft.get('status') == 2:
                    break
            if ft.get('status') != 2:
                print('fight', fid, 'not finished', flush=True); continue
            logs = lw.get('/fight/get-logs/%d' % fid); s = json.dumps(logs)
            d = ft['data']; by_name = {'%s%d' % (PFX, k): ai for k, ai in enumerate(ais)}
            lab = {l['id']: by_name.get(l['name'], '?') for l in d['leeks'] if not l.get('summon')}
            turns = max([a[1] for a in d['actions'] if a[0] == 6] or [1])
            json.dump({'i': i, 'fid': fid, 'seed': ft.get('seed'), 'ai': lab, 'winner': ft.get('winner'), 'leeks': d['leeks'], 'actions': d['actions'],
                       'logs': logs, 'turns': turns, 'type': ft.get('type'), 'context': ft.get('context')}, open('%s/%d.json' % (out, i), 'w'))
            ko = [int(x) for x in re.findall(r'V10K T\d+ [^"]*?ops (\d+)', s)]
            print('fight %d (%d of %d): type %s, %d leeks, %d turns | V10 errors %d, cuts %d, other error lines %d | turn ops max %dk' % (
                fid, i + 1, n, ft.get('type'), len(lab), turns, s.count('V10 error'), s.count('too_much_ops'), len(re.findall(r'\[\d+, [38], ', s)),
                (max(ko) if ko else 0) // 1000), flush=True)
            for m in re.findall(r'V10 error[^"]*|V10 multi error[^"]*|V10 air error[^"]*', s)[:4]:
                print('   !!', m[:220])
        finally:
            try:
                lw.call('DELETE', '/test-scenario/delete', id=sid)
            except Exception:
                pass
finally:
    for lid in made:
        try:
            lw.call('DELETE', '/test-leek/delete', id=lid)
        except Exception as ex:
            print('test leek not deleted', lid, ex)
    print('test leeks deleted:', len(made))
