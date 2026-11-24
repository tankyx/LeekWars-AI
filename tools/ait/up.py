"""up.py <local file> <tag>: minify and write to the scratch server file 10.0/V10/v10_chk_<tag>.py (main account), read back.
up.py --bin <tag>: move that scratch file to the server bin."""
import os
import sys, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
from upload_v10 import minify
lw = LWSession('main')
if sys.argv[1] == '--bin':
    tag = sys.argv[2]; assert re.fullmatch(r'[a-z0-9_]+', tag)
    print(lw.s.delete('https://leekwars.com/api/ai/delete', data={'path': '10.0/V10/v10_chk_%s.py' % tag}).text[:200]); sys.exit()
tag = sys.argv[2]; assert re.fullmatch(r'[a-z0-9_]+', tag)
path = '10.0/V10/v10_chk_%s.py' % tag
code = minify(open(sys.argv[1]).read())
r = lw.s.post('https://leekwars.com/api/ai/write', data={'path': path, 'code': code}).json()
res = (r.get('result') or {}).get(path)
if not res: sys.exit('upload failed: %s' % str(r)[:300])
back = lw.s.post('https://leekwars.com/api/ai/read', data={'path': path}).json()
print('uploaded %s: %d chars, lines %s, problems %s, read-back %s' % (path, len(code), res.get('total_lines'), res.get('problems') or 'none', 'ok' if (back.get('code') or back.get('ai', {}).get('code')) == code else 'MISMATCH'))
