"""wait_night.py <round id> <night> [max minutes]: poll the live endpoint until the night's ranking is published, print progress changes."""
import os
import sys, json, time, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
rid, night = int(sys.argv[1]), int(sys.argv[2]); mx = float(sys.argv[3]) if len(sys.argv) > 3 else 25
lw = LWSession('main'); t0 = time.time(); last = None
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S')
while time.time() - t0 < mx * 60:
    try:
        lv = lw.get('/ai-tournament/live/%d' % rid); r = lw.get('/ai-tournament/results/%d/%d/1' % (rid, night))
    except Exception as ex:
        print(now(), 'error', str(ex)[:80], flush=True); time.sleep(20); continue
    key = (lv.get('state'), lv.get('done'), lv.get('total'), r.get('total'))
    if key != last and (last is None or key[0] != last[0] or key[2] != last[2] or key[3] != last[3] or (key[1] or 0) - (last[1] or 0) >= 100):
        print(now(), 'live state %s done %s of %s | published results rows %s' % key, flush=True); last = key
    if (r.get('total') or 0) > 0 and lv.get('state') != 1:
        print(now(), 'PUBLISHED', flush=True); break
    time.sleep(20)
else:
    print(now(), 'gave up waiting', flush=True)
