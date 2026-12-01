#!/usr/bin/env python3
"""Level the godson accounts' leeks (owner 2026-11-04: Brocanteur2 / Brocanteur3, sponsored by Virus - the referral
counts the godsons' total recursive level). Spends each account's garden credits on solo fights against the weakest
offered opponent (one fight in flight per leek: a fight is what regenerates the offers), and the new capital after
every --check fights with xp_farm's tier-aware spender.

    python3 tools/godson_farm.py                         # every godson account, all credits
    python3 tools/godson_farm.py --accts brocanteur2 --max 10
Log: data/ladder/godson_farm.csv (date, account, leek, fights, wins, level, xp, talent)
"""
import argparse, csv, os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lw_api import LWSession
import xp_farm as xf

ACCTS = {'brocanteur2': [135764, 136165], 'brocanteur3': [135765, 136166]}   # owner added a second leek 2026-11-14
# total-stat targets in order (first unmet gets the capital; TP / MP wait until the next point is affordable).
# 2026-11-19 build pass (owner: "update the builds"): the twin test (NotPetya's life build ~370 talent against the TP
# build's ~215) and local runs against clones of their real opponents (TP 15 / life 546: 12 of 16, TP 12 / life 1086:
# 16 of 16) both say life before TP. Totals include the components (spring +20 STR, propulsor +1 MP, apple +100 life).
PLAN = [('strength', 220), ('life', 500), ('tp', 11), ('mp', 4), ('tp', 12), ('life', 1500), ('strength', 320), ('life', 99999)]
PLANS = {}
# kit by priority: a leek carries the first max_weapons / max_chips items it has the level for (template, level);
# missing ones are bought with the account's habs. Chips: stalactite, flame, flash, protein, shield, helmet, cure,
# spark (the only damage without line of sight), rock, motivation, then bandage, pebble, ice, shock. Local runs could
# not separate shield + helmet from bandage + spark (19-21 wins of 32 each), so the kit carries a bit of both.
WEAPONS = [(38, 8), (40, 85), (42, 38), (45, 27), (37, 1)]   # ITEM ids (template, level): machine gun, destroyer (lvl 85), laser, magnum, pistol (2026-11-26: MG + destroyer beat MG + laser 17-3 for WannaCrypt)
CHIPS = [(30, 50), (5, 29), (6, 24), (8, 6), (20, 35), (21, 10), (4, 20), (18, 19), (7, 13), (15, 14),
         (3, 3), (19, 4), (2, 9), (1, 2)]
# components by level, crafted from the account's own recipes and stock when it has them (nothing is bought):
# apple +100 life, spring +20 STR +40 AGI, ram +4 chip slots, fan +40 frequency, cd +40 WIS, core +4 cores,
# propulsor +1 MP (-30 RES), motherboard +2 chip slots +2 cores +40 life
COMPONENTS = [(5, 'apple'), (7, 'spring'), (11, 'ram'), (21, 'fan'), (33, 'cd'), (41, 'core'), (44, 'propulsor'),
              (49, 'motherboard')]
LOG = os.path.join(ROOT, 'data', 'ladder', 'godson_farm.csv')
_DATA = {}


def components(lw, lid):
    """Craft (owned recipe + ingredients in stock) and equip the COMPONENTS the leek has the level for."""
    try:
        if not _DATA:
            import craft_check
            _DATA.update(craft_check.data(lw))
        items = {int(k): v for k, v in _DATA['items'].items()}
        tid = {v['name']: t for t, v in items.items()}
        recipe = {s['result']: (int(rid), [x for x in s['items'] if x]) for rid, s in _DATA['schemes'].items()}
        scheme_item = {int(v['params']): t for t, v in items.items() if v['type'] == 9 and str(v.get('params') or '').isdigit()}
        l = lw.leek(lid); level = l.get('level') or 1
        for lv, comp in COMPONENTS:
            l = lw.leek(lid); slots = l.get('components') or []
            if lv > level or tid[comp] in [c['template'] for c in slots if c] or None not in slots:
                continue
            f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
            inst = next((x['id'] for x in f.get('components') or [] if x['template'] == tid[comp]), None)
            if inst is None:
                rid, ing = recipe.get(tid[comp], (None, []))
                stock = {}
                for k in ('resources', 'components'):
                    for x in f.get(k) or []:
                        stock[x['template']] = stock.get(x['template'], 0) + (x.get('quantity') or 1)
                if rid is None or scheme_item.get(rid) not in [x['template'] for x in f.get('schemes') or []] \
                        or any(stock.get(t, 0) < q for t, q in ing):
                    continue
                r = lw.post('/item/craft', scheme_id=rid); time.sleep(0.6)
                f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
                inst = next((x['id'] for x in f.get('components') or [] if x['template'] == tid[comp]), None)
                print('%s: crafted %s -> %s' % (l['name'], comp, 'ok' if inst else str(r)[:80]), flush=True)
            if inst is not None:
                r = lw.post('/leek/add-component', leek_id=lid, component_id=inst, index=slots.index(None))
                print('%s: equip %s -> %s' % (l['name'], comp, str(r)[:80]), flush=True); time.sleep(0.5)
    except Exception as ex:                       # never let a crafting hiccup stop the night's fights
        print('components %s: %s' % (lid, ex), flush=True)


def kit(lw, lid):
    """Bring the leek's weapons / chips to the priority lists' state for its level and slots (buys what is missing)."""
    l = lw.leek(lid); level = l.get('level') or 1
    for kind, prio, cap in (('weapon', WEAPONS, l.get('max_weapons') or 2), ('chip', CHIPS, l.get('max_chips') or 6)):
        want = [t for t, lv in prio if lv <= level][:cap]
        have = {x['template']: x['id'] for x in l[kind + 's']}
        for tpl, inst in have.items():
            if tpl not in want:
                lw.s.delete('https://leekwars.com/api/leek/remove-%s' % kind, data={'leek_id': lid, kind + '_id': inst})
                time.sleep(0.5)
        for tpl in want:
            if tpl in have:
                continue
            f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
            inst = next((x['id'] for x in f.get(kind + 's') or [] if x.get('template') == tpl), None)
            if inst is None:
                r = lw.post('/market/buy-habs', item_id=tpl)
                inst = r.get('item') if isinstance(r, dict) else None
                print('%s: bought %s %s -> %s' % (l['name'], kind, tpl, str(r)[:80]), flush=True)
            if inst is not None:
                r = lw.post('/leek/add-%s' % kind, leek_id=lid, **{kind + '_id': inst})
                print('%s: equip %s %s -> %s' % (l['name'], kind, tpl, str(r)[:80]), flush=True)
            time.sleep(0.5)


XP_LOCK_LEVEL = 100     # owner 2026-11-27: "exp lock the godsons to level 100" - XP blocked once a leek reaches it


def xp_lock(lw, lid, l):
    """Block the leek's XP once it is at XP_LOCK_LEVEL or above (fights still count for talent). Returns l."""
    if (l.get('level') or 0) >= XP_LOCK_LEVEL and not l.get('xp_blocked'):
        r = lw.s.put('https://leekwars.com/api/leek/set-xp-blocked', data={'leek_id': lid, 'xp_blocked': 'true'})
        l = lw.leek(lid)
        print('%s: level %s, XP blocked -> %s (%s)' % (l.get('name'), l.get('level'), l.get('xp_blocked'), r.status_code), flush=True)
    return l


def farm(acct, lid, cap, check, out):
    lw = LWSession(acct)
    l = xp_lock(lw, lid, lw.leek(lid)); name = l['name']
    xf.CAPITAL_PLAN[name] = PLANS.get(lid, PLAN)
    credits = cap
    lvl0 = l.get('level'); wins = n = 0
    components(lw, lid); xf.spend_capital(lw, lid, name); kit(lw, lid)
    for i in range(credits):
        opps = (lw.get('/garden/get-leek-opponents/%d' % lid) or {}).get('opponents') or []
        if not opps:
            print('%s: no opponents offered - stop' % acct, flush=True); break
        tgt = min(opps, key=lambda o: (o.get('level') or 0, o.get('talent') or 0))
        r = lw.post('/garden/start-solo-fight', leek_id=lid, target_id=tgt['id'])
        fid = r.get('fight') if isinstance(r, dict) else (r if isinstance(r, int) else None)
        if not fid:
            print('%s: start failed %s' % (acct, str(r)[:120]), flush=True); break
        f = {}
        for _ in range(40):
            time.sleep(3)
            f = lw.get('/fight/get/%d' % fid); f = f.get('fight', f)
            if f.get('status') == 2:
                break
        n += 1
        team = 1 if any(x.get('id') == lid for x in f.get('leeks1') or []) else 2
        wins += f.get('winner') == team
        if not l.get('xp_blocked'):
            l = xp_lock(lw, lid, lw.leek(lid))        # the fight that reaches level 100 is the last that gives XP
        if n % check == 0:
            xf.spend_capital(lw, lid, name); kit(lw, lid)
            l = lw.leek(lid)
            print('%s %s: %d fights, %d wins, level %s' % (acct, name, n, wins, l.get('level')), flush=True)
    components(lw, lid); xf.spend_capital(lw, lid, name); kit(lw, lid)
    l = lw.leek(lid)
    out[(acct, lid)] = (name, n, wins, lvl0, l.get('level'), l.get('xp'), l.get('talent'),
                 {s: l.get('total_' + s) for s in ('life', 'strength', 'tp', 'mp')})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--accts', default=','.join(ACCTS))
    ap.add_argument('--max', type=int, default=1000, help='fights per account at most')
    ap.add_argument('--check', type=int, default=10, help='spend capital every N fights')
    a = ap.parse_args()
    out = {}
    th = []
    for x in a.accts.split(','):
        if not x:
            continue
        try:                             # owner 2026-11-25: the market's pack of 50 fights, bought with habs every day
            import buy_fights            # (accounts and limits: data/ladder/fight_pack.json)
            buy_fights.buy(x, log=lambda m: print(m, flush=True))
        except Exception as ex:
            print('fight pack %s: %s' % (x, ex), flush=True)
        g = LWSession(x).get('/garden/get'); g = g.get('garden', g)
        total = min(int(g.get('fights') or 0), a.max); lids = ACCTS[x]
        try:                             # owner 2026-11-25: the bought fights are stocked, only the free ones are played
            total = min(total, buy_fights.free_fights(LWSession(x)))
        except Exception as ex:
            print('free fights %s: %s' % (x, ex), flush=True)
        for i, lid in enumerate(lids):
            # the account's fights are shared evenly; the remainder goes to the newest leek
            share = total // len(lids) + (total % len(lids) if i == len(lids) - 1 else 0)
            th.append(threading.Thread(target=farm, args=(x, lid, share, a.check, out)))
    for t in th:
        t.start()
    for t in th:
        t.join()
    new = not os.path.exists(LOG)
    with open(LOG, 'a', newline='') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(['date', 'acct', 'leek', 'fights', 'wins', 'level', 'xp', 'talent'])
        for (acct, _), (name, n, wins, l0, l1, xp, tal, st) in out.items():
            w.writerow([time.strftime('%Y-%m-%d'), acct, name, n, wins, l1, xp, tal])
            print('== %s %s: %d fights, %d wins, level %s -> %s, talent %s, stats %s' % (acct, name, n, wins, l0, l1, tal, st))


if __name__ == '__main__':
    main()
