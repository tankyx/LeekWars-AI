import sys, json, collections
sys.path.insert(0, '/home/ubuntu/LeekWars-AI/tools/ait')
from br_night import dist
fn, us, t0 = sys.argv[1], sys.argv[2], int(sys.argv[3])
j = json.load(open(fn)); f = j.get('fight') or j; dd = f['data']
items = json.load(open('/home/ubuntu/LeekWars-AI/data/lw_data_all.json')) if False else None
L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
nm = {l['id']: l.get('name') for l in dd['leeks']}
owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in dd['leeks']}
me = [i for i in L if nm[i] == us][0]
cell = {l['id']: l.get('cellPos') for l in dd['leeks']}; life = {i: l['life'] for i, l in L.items()}
turn = 1; cur = None; row = None; died = set()
def flush():
    if row and row['who'] in L and row['t'] >= t0 and not died >= set(L) - {row['who']}:
        print('T%-3d %-14s life %4d  %s' % (row['t'], nm[row['who']], life[row['who']], ' '.join(row['ev'])))
for a in dd['actions']:
    c = a[0]
    if c == 6: turn = a[1]
    elif c == 7:
        flush(); cur = a[1]; row = {'t': turn, 'who': cur, 'ev': []} if cur in L or owner.get(cur) in L else None
        if row and cur not in L: row = None
        if row:
            en = [k for k in L if k != cur and k not in died]
            row['ev'].append('d%s' % min([dist(cell[cur], cell[k]) for k in en] or [0]))
    elif c == 10:
        if row and a[1] == row['who']: row['ev'].append('mv%d' % len(a[3]) if len(a) > 3 and isinstance(a[3], list) else 'mv')
        cell[a[1]] = a[2]
        if row and a[1] == row['who']:
            en = [k for k in L if k != a[1] and k not in died]
            row['ev'].append('->d%s' % min([dist(cell[a[1]], cell[k]) for k in en] or [0]))
    elif c == 12 and row: row['ev'].append('C%s' % a[1:3])
    elif c == 16 and row: row['ev'].append('W%s' % a[1:3])
    elif c == 13 and row: row['ev'].append('set%s' % a[1])
    elif c in (101, 107, 110, 108) and a[1] in L:
        life[a[1]] -= a[2]
        if row: row['ev'].append('%s-%d' % (nm[a[1]][:4], a[2]))
    elif c in (103, 104) and a[1] in L:
        life[a[1]] += a[2]
        if row: row['ev'].append('%s+%d' % (nm[a[1]][:4], a[2]))
    elif c == 5 and a[1] in L: died.add(a[1])
flush()
