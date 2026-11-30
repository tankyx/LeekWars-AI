"""ladder_equip.py [limit]: current chips / weapons of the leeks in the ladder fight sample -> data/race/ladder_equip.json
(the fight files carry no equipment; the leek's current kit has no win / loss bias, unlike the items it used)."""
import sys, os, json, gzip, glob, random, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'race', 'ladder_equip.json')
lim = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
fs = sorted(glob.glob(os.path.join(ROOT, 'data/prod/fights/*/*.json.gz'))); random.Random(1).shuffle(fs)
ids = set()
for p in fs[:lim]:
    try:
        f = json.load(gzip.open(p, 'rt')); f = f.get('fight', f) if 'data' not in f else f
        for k in ('leeks1', 'leeks2'):
            for l in f.get(k) or []:
                ids.add(l['id'])
    except Exception:
        pass
cache = json.load(open(OUT)) if os.path.exists(OUT) else {}
lw = LWSession('main'); n = 0
for lid in sorted(ids):
    if str(lid) in cache:
        continue
    for _ in range(4):
        try:
            r = lw.get('/leek/get/%d' % lid); l = r.get('leek', r) if isinstance(r, dict) else {}
            if isinstance(l, dict) and 'chips' in l:
                cache[str(lid)] = {'name': l.get('name'), 'chips': [c['template'] for c in l.get('chips') or []],
                                   'weapons': [w['template'] for w in l.get('weapons') or []]}
            break
        except Exception:
            time.sleep(2)
    n += 1
    if n % 100 == 0:
        json.dump(cache, open(OUT, 'w')); print(n, 'of', len(ids), flush=True)
    time.sleep(0.25)
json.dump(cache, open(OUT, 'w')); print('done', len(cache), 'leeks')
