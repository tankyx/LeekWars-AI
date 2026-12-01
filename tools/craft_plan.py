#!/usr/bin/env python3
"""craft_plan.py <account> <component>[:n] [...] [--apply]: craft a list of components from an account's own stock.

Simulates the list IN ORDER against the farmer's stock (resources, spare components, chips, weapons, potions),
crafting sub-components through the recipes the account owns. Prints, per target, the crafts it takes (deepest
first) or what is missing at the leaves (and the recipes the account does not own). Read-only without --apply;
with --apply every craft is sent (`POST /item/craft {scheme_id}`) and the stock re-read at the end.
`craft_plan.py <account> --list` prints every component: recipe owned, how many the stock makes alone, or what lacks."""
import collections, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lw_api import LWSession
import craft_check


def load(lw):
    D = craft_check.data(lw)
    items = {int(k): v for k, v in D['items'].items()}
    schemes = {int(k): v for k, v in D['schemes'].items()}
    by_result = collections.defaultdict(list)
    for rid, s in schemes.items():
        by_result[s['result']].append(rid)
    f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
    stock = collections.Counter()
    for k in ('resources', 'components', 'chips', 'weapons', 'potions'):
        for x in f.get(k) or []:
            if k == 'components' and x.get('stats'):
                continue                       # an altered part does not count as an ingredient
            stock[x['template']] += x.get('quantity') or 1
    sch_item = {t: int(v['params']) for t, v in items.items() if v['type'] == 9 and str(v.get('params') or '').isdigit()}
    owned = {sch_item[x['template']] for x in f.get('schemes') or [] if x['template'] in sch_item}
    hab = next((t for t, v in items.items() if v.get('name') == 'hab'), None)
    if hab is not None:
        stock[hab] = f.get('habs') or 0
    return D, items, schemes, by_result, stock, owned, f


def make(t, n, st, ctx, crafts, missing, depth=0):
    """Take n of template t out of stock st, crafting what lacks. Appends (scheme id, result, runs) to crafts and
    (template, quantity) to missing. Returns True when fully served."""
    items, schemes, by_result, owned = ctx
    if st[t] >= n:
        st[t] -= n; return True
    need = n - st[t]; st[t] = 0
    rids = by_result.get(t, [])
    if not rids or depth > 6:
        missing.append((t, need, 'not in stock')); return False
    rid = next((r for r in rids if r in owned), None)
    if rid is None:
        missing.append((t, need, 'recipe not owned')); return False
    q = schemes[rid].get('quantity') or 1; runs = -(-need // q); ok = True
    for i, c in (x for x in schemes[rid]['items'] if x):
        ok = make(i, c * runs, st, ctx, crafts, missing, depth + 1) and ok
    if ok:
        crafts.append((rid, t, runs)); st[t] += runs * q - need
    return ok


def main():
    acc = sys.argv[1]; args = [a for a in sys.argv[2:] if not a.startswith('--')]; apply_ = '--apply' in sys.argv
    lw = LWSession(acc); D, items, schemes, by_result, stock, owned, f = load(lw)
    nm = lambda t: items.get(t, {}).get('name', str(t)); tid = {v['name']: t for t, v in items.items()}
    ctx = (items, schemes, by_result, owned)
    if '--list' in sys.argv:
        for c in sorted(D['components'].values(), key=lambda c: items.get(c['template'], {}).get('level') or 0):
            t = c['template']; k = 0; st = stock.copy(); miss = []
            while k < 9:
                cr = []; ms = []; tr = st.copy()
                if not make(t, 1, tr, ctx, cr, ms) or not cr:
                    miss = ms; break
                st = tr; k += 1
            own = any(r in owned for r in by_result.get(t, []))
            agg = collections.Counter()
            for mt, q, why in miss: agg[(nm(mt), why)] += q
            print('%-18s lvl %-3s %s  craftable %d%s' % (nm(t), items[t].get('level'), 'recipe' if own else '  -   ', k,
                  ('' if k else '  lacks: ' + ', '.join('%s x%d%s' % (a[0], q, '' if a[1] == 'not in stock' else ' (' + a[1] + ')') for a, q in agg.items()))))
        return
    plan = []; st = stock.copy(); bad = False
    for a in args:
        name, _, n = a.partition(':'); n = int(n or 1); t = tid[name]
        for _ in range(n):
            cr = []; ms = []; tr = st.copy()
            tr[t] = 0                              # a spare one in stock is not "crafted": always build a fresh unit
            if make(t, 1, tr, ctx, cr, ms):
                keep = st[t]; st = tr; st[t] += keep + 1; plan += cr
                print('%-16s ok: %s' % (name, ' > '.join('%s x%d' % (nm(r), k) for _, r, k in cr)))
            else:
                bad = True; agg = collections.Counter()
                for mt, q, why in ms: agg[(nm(mt), why)] += q
                print('%-16s MISSING: %s' % (name, ', '.join('%s x%d%s' % (k[0], q, '' if k[1] == 'not in stock' else ' (' + k[1] + ')') for k, q in agg.items())))
    used = {nm(t): stock[t] - st[t] for t in stock if stock[t] - st[t] > 0}
    print('consumed: %s' % json.dumps(dict(sorted(used.items(), key=lambda kv: -kv[1])[:40])))
    if apply_ and not bad:
        for rid, t, runs in plan:
            for _ in range(runs):
                r = lw.post('/item/craft', scheme_id=rid); time.sleep(0.6)
                print('craft %s (scheme %d) -> %s' % (nm(t), rid, str(r)[:100]), flush=True)
    elif apply_:
        print('nothing crafted: the list does not fit the stock')


if __name__ == '__main__':
    main()
