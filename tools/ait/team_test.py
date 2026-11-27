"""team_test.py <round id> <results json> <top n> <out dir> [skip]: official AI tournament test fights (team modes: one named
opponent a fight) with the REGISTERED file, against the top-n farmers of a night's results (one fight each, best
first); each fight + our logs saved to <out dir>. 50 tests a day, also capped per opponent per round."""
import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
rid, resf, top, out = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
skip = int(sys.argv[5]) if len(sys.argv) > 5 else 0
os.makedirs(out, exist_ok=True); lw = LWSession('main')
r = json.load(open(resf)); rows = r.get('rows') or r.get('results') or []
opps = [x['farmer'] for x in sorted(rows, key=lambda x: -x['score']) if x['farmer'] != lw.farmer['id']][skip:skip + top]
for k, opp in enumerate(opps):
    rq = lw.s.post('https://leekwars.com/api/ai-tournament/test', json={'tournament_id': rid, 'opponents': [opp]})
    try:
        j = rq.json()
    except Exception:
        j = {}
    fid = j.get('fight')
    if not fid:
        print('refused vs %d: %s %s' % (opp, rq.status_code, rq.text[:200]), flush=True)
        if 'remaining' in rq.text or rq.status_code == 429:
            break
        continue
    ft = {}
    for _ in range(150):
        time.sleep(4); ft = lw.get('/fight/get/%d' % fid); ft = ft.get('fight', ft)
        if ft.get('status') == 2:
            break
    if ft.get('status') != 2:
        print('fight', fid, 'not finished', flush=True); continue
    json.dump({'fight': ft, 'logs': lw.get('/fight/get-logs/%d' % fid)}, open('%s/%d.json' % (out, fid), 'w'))
    us = 1 if ft.get('farmer1') == lw.farmer['id'] else 2
    w = ft.get('winner')
    print('fight %d vs %d: %s, %s tests left' % (fid, opp, 'W' if w == us else ('D' if w == 0 else 'L'), j.get('remaining')), flush=True)
