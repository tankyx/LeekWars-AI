"""follow.py <start> <k> <stride>: live crawl of AI tournament fights (env TOURN = tournament id, default 14; env NIGHT =
night number for the progress check; env OUT = output dir, default ./all next to this script) while the night runs.
Walks ids start+k, start+k+stride, ...; at the frontier (fight not found) waits and retries; tournament fights not
finished yet go to a retry list; exits when the night is done and 400 ids in a row are missing."""
import sys, os, json, time
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools')
from lw_api import LWSession
lw = LWSession('main')
D = (os.environ.get('OUT') or os.path.dirname(os.path.abspath(__file__)) + '/all').rstrip('/') + '/'; SK = D + '../skip.txt'
os.makedirs(D, exist_ok=True)
TOURN = int(os.environ.get('TOURN', '14'))
NIGHT = os.environ.get('NIGHT', '1')
start, k, stride = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
fid = start + k; miss = 0; pend = []; saved = 0; last_chk = 0; night_done = False
def get(i):
    try:
        f = lw.get('/fight/get/%d' % i)
    except Exception:
        return None
    f = f.get('fight', f) if isinstance(f, dict) else None
    return f if isinstance(f, dict) and 'context' in f else None
def handle(i, f):
    global saved
    if f.get('context') == 4 and f.get('tournament') == TOURN:
        if f.get('status') == 2:
            json.dump(f, open(D + '%d.json' % i, 'w')); saved += 1; return True
        return False                     # still running: retry later
    open(SK, 'a').write('%d\n' % i); return True
while True:
    if time.time() - last_chk > 60:
        try:
            t = lw.get('/ai-tournament/get/%d' % TOURN); t = t.get('tournament', t); p = (t.get('progress') or {}).get(NIGHT) or {}
            night_done = p.get('total') and p.get('done') == p.get('total')
        except Exception:
            pass
        last_chk = time.time()
        if pend:                         # retry unfinished tournament fights
            still = []
            for i in pend:
                f = get(i)
                if f is None or not handle(i, f): still.append(i)
                time.sleep(0.1)
            pend = still
        print(time.strftime('%H:%M:%S'), 'at', fid, 'saved', saved, 'pending', len(pend), 'done' if night_done else '', flush=True)
    if os.path.exists(D + '%d.json' % fid):
        fid += stride; continue
    f = get(fid)
    if f is None:
        miss += 1
        if miss <= 30 // stride:
            fid += stride; continue      # maybe a gap: look a little further
        first = fid - (miss - 1) * stride
        ahead = None
        for j in range(1, 6):            # anything beyond? then the misses were a real gap
            ahead = get(fid + j * 10 * stride)
            if ahead is not None: break
        if ahead is not None:
            miss = 0; fid += stride; continue
        if night_done and not pend:
            break
        fid = first; miss = 0; time.sleep(15); continue   # the frontier: rewind to the first miss and wait
    miss = 0
    if not handle(fid, f): pend.append(fid)
    fid += stride; time.sleep(0.08)
print('finished at', fid, 'saved', saved, flush=True)
