"""br_test.py <round id> <n> [out dir]: official AI tournament test fights (free-for-all: no opponent to name) with the
REGISTERED file, 50 a day; each fight + our logs saved to <out dir> (default $AIT_DIR/r<round-6>test/). Prints what is left."""
import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
rid, n = int(sys.argv[1]), int(sys.argv[2]); out = sys.argv[3] if len(sys.argv) > 3 else S + 'r%dtest' % (rid - 6)
os.makedirs(out, exist_ok=True); lw = LWSession('main')
for k in range(n):
    r = lw.s.post('https://leekwars.com/api/ai-tournament/test', json={'tournament_id': rid, 'opponents': []})
    try:
        j = r.json()
    except Exception:
        j = {}
    fid = j.get('fight')
    if not fid:
        print('refused', r.status_code, r.text[:200], flush=True); break
    ft = {}
    for _ in range(120):
        time.sleep(4); ft = lw.get('/fight/get/%d' % fid); ft = ft.get('fight', ft)
        if ft.get('status') == 2:
            break
    if ft.get('status') != 2:
        print('fight', fid, 'not finished', flush=True); continue
    json.dump({'fight': ft, 'logs': lw.get('/fight/get-logs/%d' % fid)}, open('%s/%d.json' % (out, fid), 'w'))
    print('fight %d saved, %s tests left today' % (fid, j.get('remaining')), flush=True)
