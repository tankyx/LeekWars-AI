#!/usr/bin/env python3
"""tp_forge.py <account> <leek>:<slot> | <component id>  <cap habs> [p_min=0.07] [break_max=0.06] [tries=20] [goal=clock]:
+1 TP attempts on one component, every try previewed first.

Per try: every recipe "goal + up to 7 vitamins (c, k, d, e, a) from the stock" in the dose band is previewed (free);
the one with the best success probability is cast if it clears p_min and stays under break_max. Stops on success, on
ANY break (the part's state is printed: a stripped RAM / TP / core has to be looked at by hand), when no recipe clears
the bar, when the stock runs out, or at the habs cap. Logs every cast to data/builds/forge_<id>.jsonl."""
import itertools, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lw_api import LWSession
import craft_check


def main():
    acc, target, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
    opt = dict(a.split('=', 1) for a in sys.argv[4:] if '=' in a)
    p_min = float(opt.get('p_min', 0.07)); b_max = float(opt.get('break_max', 0.06)); tries = int(opt.get('tries', 20)); goal = opt.get('goal', 'clock')
    lo, hi = int(opt.get('lo', 100)), int(opt.get('hi', 460))
    lw = LWSession(acc); D = craft_check.data(lw)
    A = {v['name']: v for v in D['alterations']['alterations'].values()}; by_tpl = {v['template']: v['name'] for v in A.values()}
    if ':' in target:
        leek, slot = target.split(':'); lid = next(int(i) for i, v in (lw.farmer.get('leeks') or {}).items() if v.get('name') == leek)
        cid = lw.leek(lid)['components'][int(slot)]['id']
    else:
        cid = int(target)
    log = open(os.path.join(ROOT, 'data', 'builds', 'forge_%d.jsonl' % cid), 'a'); spent = 0
    fill = [x for x in (opt.get('fillers') or 'vitamin_c,vitamin_k,vitamin_d,vitamin_e,vitamin_a').split(',')]
    for t in range(1, tries + 1):
        f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
        stock = {by_tpl.get(x.get('template')): x.get('quantity') or 0 for x in (f.get('alterations') or [])}
        if stock.get(goal, 0) < 1:
            print('out of %s' % goal); break
        best = None; n_pv = 0
        for counts in itertools.product(range(0, 8), repeat=len(fill)):
            if sum(counts) > 7 or any(c > stock.get(a, 0) for a, c in zip(fill, counts)):
                continue
            dose = A[goal]['number'] + sum(A[a]['number'] * c for a, c in zip(fill, counts))
            if not lo <= dose <= hi:
                continue
            combo = {goal: 1}; combo.update({a: c for a, c in zip(fill, counts) if c})
            r = lw.post('/component/alteration-preview', component_id=cid, alterations=json.dumps({str(A[k]['id']): v for k, v in combo.items()}))
            n_pv += 1; time.sleep(0.08)
            if not isinstance(r, dict) or r.get('error') or r.get('overfilled'):
                continue
            p = r.get('probability') or 0; b = r.get('break_probability') or 0
            if b <= b_max and (best is None or p > best[0]):
                best = (p, b, r.get('dose'), r.get('habs_cost') or 0, combo)
        if best is None or best[0] < p_min:
            print('try %d: no recipe clears the bar (best %s of %d previews)' % (t, best and ('p %.3f break %.3f %s' % (best[0], best[1], json.dumps(best[4]))), n_pv)); break
        p, b, dose, cost, combo = best
        if spent + cost > cap:
            print('habs cap reached (%d spent, next %d)' % (spent, cost)); break
        if t == 1:
            lo, hi = max(lo, dose - 45), min(hi, dose + 45)          # the window is known now: fewer previews per try
        d = lw.post('/component/alter', component_id=cid, alterations=json.dumps({str(A[k]['id']): v for k, v in combo.items()}))
        time.sleep(0.4)
        if not isinstance(d, dict) or d.get('error'):
            print('alter refused: %s' % str(d)[:200]); break
        spent += d.get('habs_cost') or cost; cid = d.get('id', cid)
        log.write(json.dumps({'try': t, 'combo': combo, 'p': p, 'break': b, 'result': d}) + '\n'); log.flush()
        print('try %2d: p %.1f%% break %.1f%% dose %s %s -> %s | stats %s | spent %d' % (
            t, 100 * p, 100 * b, dose, json.dumps(combo), 'SUCCESS' if d.get('success') else ('BREAK ' + json.dumps(d.get('broken')) if d.get('broken') else 'fail'),
            json.dumps(d.get('stats')), spent), flush=True)
        if d.get('success') or d.get('broken'):
            print('effective stats: %s | capacity %s' % (json.dumps(d.get('effective_stats')), json.dumps(d.get('capacity')))); break
    print('total spent %d habs' % spent)


if __name__ == '__main__':
    main()
