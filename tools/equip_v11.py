"""equip_v11.py: V11/v11.min.py written to 10.0/V10/v11.py on every account, then every leek pointed at it
(owner 2026-11-27: "equip the leeks with it"). The AI tournament registration (10.0/V10/v10_ait.py) is untouched."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lw_api import LWSession
PATH = '10.0/V10/v11.py'
NEW = open('V11/v11.min.py').read()
LEEKS = {'main': [20443, 129288, 129295, 129296], 'cure': [19703, 21175, 129801, 130236],
         'brocanteur2': [135764, 136165], 'brocanteur3': [135765, 136166]}
for acc, ids in LEEKS.items():
    lw = LWSession(acc)
    rd = lambda: (lambda b: b.get('code') or (b.get('ai') or {}).get('code'))(lw.s.post('https://leekwars.com/api/ai/read', data={'path': PATH}).json())
    if rd() != NEW:
        r = lw.s.post('https://leekwars.com/api/ai/write', data={'path': PATH, 'code': NEW}).json()
        res = (r.get('result') or {}).get(PATH) or {}      # an overwrite may answer {'modified': ts} only
        if rd() != NEW:
            print(acc, 'WRITE FAILED', str(r)[:300], '- leeks left as they are'); continue
        print(acc, PATH, 'written, read-back ok: lines %s, problems %s' % (res.get('total_lines', '?'), res.get('problems') or 'none'))
    for lid in ids:
        r = lw.post('/leek/set-ai', leek_id=lid, ai_path=PATH)
        g = lw.get('/leek/get/%d' % lid); L = g.get('leek', g)
        ai = L.get('ai'); p = ai.get('path') if isinstance(ai, dict) else ai
        print('  ', acc, lid, L.get('name'), '->', p, 'OK' if p == PATH else 'NOT SET %s' % str(r)[:200])
