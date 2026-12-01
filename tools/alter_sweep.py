#!/usr/bin/env python3
"""alter_sweep.py <account> <component instance id | leek:slot> <goal> [fillers=a,b,...] [top=N]: free preview sweep.

goal = an alteration name (clock for +1 TP on an electronic part, vitamin_pp on a fruit, register for RAM ...).
Tries the goal alone and with 1 to 7 fillers of one kind, or of two kinds, and prints the recipes by success
probability with dose, break chance and cost. Previews are free and accept recipes beyond the stock; nothing is
altered. The stock of each alteration is printed so the reachable recipes are visible."""
import itertools, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lw_api import LWSession
import craft_check


def main():
    acc, target, goal = sys.argv[1:4]
    opt = dict(a.split('=', 1) for a in sys.argv[4:] if '=' in a)
    lw = LWSession(acc); D = craft_check.data(lw)
    A = {v['name']: v for v in D['alterations']['alterations'].values()}
    items = {int(k): v for k, v in D['items'].items()}
    f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
    al = f.get('alterations') or []
    if isinstance(al, dict): al = [{'template': int(k), 'quantity': v} for k, v in al.items()]
    by_tpl = {v['template']: v['name'] for v in A.values()}
    stock = {by_tpl.get(x.get('template'), x.get('template')): x.get('quantity') for x in al}
    if ':' in target:
        leek, slot = target.split(':'); lid = next(int(i) for i, v in (lw.farmer.get('leeks') or {}).items() if v.get('name') == leek)
        c = lw.leek(lid)['components'][int(slot)]; cid = c['id']
        print('%s slot %s = %s instance %s, altered %s' % (leek, slot, items[c['template']]['name'], cid, json.dumps(c.get('stats') or {})))
    else:
        cid = int(target)
    fillers = (opt.get('fillers') or 'oscillator,varistor,duralumin,magnalium,vitamin_b6,vitamin_c,vitamin_k,vitamin_d,vitamin_e,vitamin_a,inconel,nitinol,regulator').split(',')
    rows = []; seen = set()

    def pv(combo):
        key = tuple(sorted(combo.items()))
        if key in seen: return
        seen.add(key)
        r = lw.post('/component/alteration-preview', component_id=cid, alterations=json.dumps({str(A[k]['id']): v for k, v in combo.items()}))
        time.sleep(0.12)
        if not isinstance(r, dict) or r.get('error'):
            rows.append((0.0, 1.0, 0, 0, combo, str(r)[:60])); return
        rows.append((r.get('probability') or 0.0, r.get('break_probability') or 0.0, r.get('dose') or 0, r.get('habs_cost') or 0, combo,
                     json.dumps(r.get('rolls'))[:90] + (' OVERFILLED' if r.get('overfilled') else '')))
    pv({goal: 1})
    for a in fillers:
        for n in range(1, 8):
            pv({goal: 1, a: n})
    for a, b in itertools.combinations(fillers[:6], 2):
        for n in (1, 2, 3, 4):
            for m in (1, 2, 3):
                if 1 + n + m <= 8:
                    pv({goal: 1, a: n, b: m})
    rows.sort(key=lambda r: (-r[0], r[1]))
    print('stock: %s' % json.dumps({k: v for k, v in stock.items() if isinstance(k, str)}))
    print('%d recipes previewed; best by probability:' % len(rows))
    for p, br, dose, cost, combo, note in rows[:int(opt.get('top', 12))]:
        ok = all(stock.get(k, 0) >= v for k, v in combo.items())
        print('  p %5.1f%%  break %5.1f%%  dose %-4s cost %-7s %s %s | %s' % (100 * p, 100 * br, dose, cost, 'IN STOCK ' if ok else 'need more', json.dumps(combo), note))
    errs = sorted({r[5] for r in rows if r[0] == 0 and r[5].startswith("{'error")})
    if errs: print('  refused: %s' % errs[:4])


if __name__ == '__main__':
    main()
