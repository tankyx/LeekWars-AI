"""deploy_v11.py [--dry]: V11/v11.min.py onto every ladder AI file (owner 2026-11-27: "deploy V11, keep v10_ait for the
last 2 days of the tourney"). Per file: the live content must be the build we expect (else skipped), is saved to
data/ait/port/rollback_v11/<account>_<file>, then V11 is written and read back. 10.0/V10/v10_ait.py is never touched."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lw_api import LWSession
P = 'data/ait/port/'
NEW = open('V11/v11.min.py').read()
JOBS = [('main', '10.0/V10/v10.py', 'lad_main_so.min.py'), ('main', '10.0/V10/v10_gtgabi.py', 'lad_gt_so.min.py'),
        ('main', '10.0/V10/v10_payou.py', 'lad_payou_so.min.py'), ('cure', '10.0/V10/v10.py', 'lad_main_so.min.py'),
        ('brocanteur2', '10.0/V10/v10.py', 'lad_main_so.min.py'), ('brocanteur3', '10.0/V10/v10.py', 'lad_main_so.min.py')]
dry = '--dry' in sys.argv
for acc, path, ref in JOBS:
    assert 'v10_ait' not in path
    lw = LWSession(acc)
    rd = lambda: (lambda b: b.get('code') or (b.get('ai') or {}).get('code'))(lw.s.post('https://leekwars.com/api/ai/read', data={'path': path}).json())
    live = rd()
    if live is None:
        print(acc, path, 'READ FAILED, skipped'); continue
    if live == NEW:
        print(acc, path, 'already V11'); continue
    if live != open(P + ref).read():
        print(acc, path, 'live is not', ref, '- skipped'); continue
    open(P + 'rollback_v11/%s_%s' % (acc, path.split('/')[-1]), 'w').write(live)
    if dry:
        print(acc, path, 'ok to replace (dry run)'); continue
    r = lw.s.post('https://leekwars.com/api/ai/write', data={'path': path, 'code': NEW}).json()
    res = (r.get('result') or {}).get(path)
    if not res:
        print(acc, path, 'UPLOAD FAILED', str(r)[:300]); continue
    print(acc, path, 'V11 uploaded: lines %s, problems %s, read-back %s' % (res.get('total_lines'), res.get('problems') or 'none',
                                                                        'ok' if rd() == NEW else 'MISMATCH'))
