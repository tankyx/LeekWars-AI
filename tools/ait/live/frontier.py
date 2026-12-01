"""frontier.py <known id>: the newest existing fight id (exponential probe, then binary search)."""
import sys
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools')
from lw_api import LWSession
lw = LWSession('main')


def ex(i):
    try:
        f = lw.get('/fight/get/%d' % i)
        f = f.get('fight', f) if isinstance(f, dict) else None
        return isinstance(f, dict) and 'id' in f
    except Exception:
        return False


lo = int(sys.argv[1]); step = 1000
hi = lo + step
while ex(hi):
    lo = hi; step *= 2; hi = lo + step
while hi - lo > 50:
    m = (lo + hi) // 2
    if ex(m):
        lo = m
    else:
        hi = m
print(lo)
