#!/usr/bin/env python3
"""comp_swap.py <account> <leek name> <old component | empty> <new component> [--apply]: put a spare PLAIN component
on a leek in place of another one (or in its first empty slot).

Checks first: the leek has the level, does not already wear the new template (the server refuses duplicates), and
what the swap does to the chip slots (RAM) - a leek that loses slots has its last chips taken off by the server, so
the chips it wore are listed before and compared after. On a failed add the old part is put back.
Without --apply nothing is sent. Prints the totals before and after."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lw_api import LWSession
import craft_check


def main():
    acc, leek, old, new = sys.argv[1:5]; apply_ = '--apply' in sys.argv
    lw = LWSession(acc); D = craft_check.data(lw)
    items = {int(k): v for k, v in D['items'].items()}; nm = lambda t: items.get(t, {}).get('name', str(t))
    tid = {v['name']: t for t, v in items.items()}
    comps = {v['template']: dict(v['stats']) for v in D['components'].values()}
    lid = next(int(i) for i, v in (lw.farmer.get('leeks') or {}).items() if v.get('name') == leek)
    l = lw.leek(lid); cs = l.get('components') or []
    tot = lambda x: {k[6:]: x[k] for k in ('total_life', 'total_strength', 'total_magic', 'total_wisdom', 'total_resistance', 'total_agility', 'total_science',
                                            'total_tp', 'total_mp', 'total_ram', 'total_cores', 'total_frequency') if k in x}
    if any(c and nm(c['template']) == new for c in cs):
        sys.exit('%s already wears a %s' % (leek, new))
    if (items[tid[new]].get('level') or 0) > l['level']:
        sys.exit('%s is level %s, %s needs %s' % (leek, l['level'], new, items[tid[new]].get('level')))
    if old == 'empty':
        idx = next((i for i, c in enumerate(cs) if not c), None); inst_old = None
        if idx is None: sys.exit('no empty slot on %s' % leek)
    else:
        idx = next((i for i, c in enumerate(cs) if c and nm(c['template']) == old), None)
        if idx is None: sys.exit('%s does not wear a %s' % (leek, old))
        inst_old = cs[idx]['id']
    f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
    stack = next((x['id'] for x in f.get('components') or [] if x['template'] == tid[new] and not x.get('stats')), None)
    d_ram = comps[tid[new]].get('ram', 0) - (comps.get(tid.get(old), {}).get('ram', 0) if old != 'empty' else 0)
    if inst_old is not None and cs[idx].get('stats'):
        d_ram -= (cs[idx]['stats'] or {}).get('ram', 0)
    chips0 = [(c['template'], c['id']) for c in l.get('chips') or []]
    print('%s %s: slot %d %s -> %s | chip slots %s -> %s, %d chips worn | spare %s in stock: %s' % (
        acc, leek, idx, old, new, l.get('max_chips'), (l.get('max_chips') or 0) + d_ram, len(chips0), new, 'yes' if stack else 'NO'))
    print('   before: %s' % json.dumps(tot(l)))
    if not apply_ or stack is None:
        return
    if inst_old is not None:
        r1 = lw.call('DELETE', '/leek/remove-component', leek_id=lid, component_id=inst_old); time.sleep(0.5)
    r2 = lw.post('/leek/add-component', leek_id=lid, component_id=stack, index=idx); time.sleep(0.5)
    l2 = lw.leek(lid); got = (l2.get('components') or [None] * 8)[idx]
    if not got or nm(got['template']) != new:
        print('   FAILED: %s' % str(r2)[:200])
        if inst_old is not None:
            f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
            back = next((x['id'] for x in f.get('components') or [] if x['id'] == inst_old), None) or \
                next((x['id'] for x in f.get('components') or [] if x['template'] == tid[old]), None)
            if back is not None:
                print('   old part back: %s' % str(lw.post('/leek/add-component', leek_id=lid, component_id=back, index=idx))[:120])
        return
    chips1 = {c['template'] for c in l2.get('chips') or []}
    lost = [nm(t) for t, _ in chips0 if t not in chips1]
    print('   after:  %s' % json.dumps(tot(l2)))
    print('   chips now %d/%s%s' % (len(l2.get('chips') or []), l2.get('max_chips'), (' | TAKEN OFF by the server: ' + ', '.join(lost)) if lost else ''))


if __name__ == '__main__':
    main()
