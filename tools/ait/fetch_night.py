"""fetch_night.py <round id> <night>: tournament get, my-fights and all result pages for one night."""
import os
import sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
rid, night = int(sys.argv[1]), int(sys.argv[2])
lw = LWSession('main')
def fetch(path):
    for i in range(6):
        try:
            return lw.get(path)
        except Exception as e:
            err = e; time.sleep(1.5 * (i + 1))
    raise SystemExit('cannot fetch %s: %s' % (path, err))
g = fetch('/ai-tournament/get/%d' % rid); json.dump(g, open(S + 'get_%d_n%d.json' % (rid, night), 'w'))
t = g.get('tournament', g)
print('keys', sorted(t.keys()))
for k in ('night_times', 'next_freeze', 'night', 'nights', 'status', 'state', 'current_night', 'participants', 'registered'):
    if k in t: print(k, t[k])
mf = fetch('/ai-tournament/my-fights/%d/%d' % (rid, night)); json.dump(mf, open(S + 'myfights_%d_%d.json' % (rid, night), 'w'))
print('my fights', len(mf.get('fights', [])), {k: v for k, v in mf.items() if k != 'fights'})
allrows = []; page = 1; me = None
while True:
    r = fetch('/ai-tournament/results/%d/%d/%d' % (rid, night, page))
    if page == 1:
        json.dump(r, open(S + 'results_%d_%d.json' % (rid, night), 'w'))
        print('page1 keys', sorted(r.keys())); me = r.get('me')
    rows = r.get('results') or r.get('rows') or r.get('ranking') or []
    if not rows: break
    allrows += rows; page += 1; time.sleep(0.25)
    if page > 30: break
json.dump({'me': me, 'rows': allrows}, open(S + 'results_%d_%d_all.json' % (rid, night), 'w'))
print('rows', len(allrows)); print('me', json.dumps(me)[:1500])
for i, r in enumerate(allrows[:8]): print(i + 1, json.dumps(r)[:300])
