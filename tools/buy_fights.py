#!/usr/bin/env python3
"""buy_fights.py [<account> ...] [--dry-run]: buy the market's pack of 50 fights with habs (owner 2026-11-25:
"automatically purchase the 50 fights from the market with the habs, everyday").

The site's calls (market and fight-pack scripts, read 2026-11-25): POST market/buy-habs-quantity {item_id: '50fights',
quantity: 1} puts ONE pack in the inventory (farmer.fight_packs, template 265) and sets farmer.habs_fights for the day
(one habs purchase a day); POST item/retrieve {template: 265, quantity: 1} -> {fights} turns a pack into 50 fights.
Paid fights are spent last: the site shows free = fights - bought_fights, paid = min(fights, bought_fights).
Owner 2026-11-25: "Stock the bought fights for now, we will use them later" -> the config's "retrieve": false keeps
every bought pack in the inventory (50 fights each whenever it is retrieved); with "retrieve": true the pack is turned
into fights at once. `free_fights(lw)` = what a nightly may spend while "spend_bought" is false (the fights already
retrieved stay in the pool). `buy_fights.py --stock` prints every configured account's packs and paid fights.
Listed price in habs = round(10,000 + ((total level - 1) / 1203) ** 1.5 x 4,990,000): 5,000,000 at total level 1204
(main, Cure), about 170,000 at total level 122 (the godson accounts); only the 50 pack is sold for habs.

Accounts and limits come from data/ladder/fight_pack.json:
    {"accounts": ["brocanteur2", "brocanteur3"], "min_habs_left": {"default": 0}, "max_price": {"default": 1000000}}
(no file / empty list = nothing is bought). One purchase per account per Paris day: a second call the same day is
skipped from the log data/ladder/fight_packs.csv (date, account, price paid, habs before / after, fights before / after).
Called by the nightly scripts before they count the credits (godson_farm.py for the godsons, daily_garden.py for main
and Cure); accounts on the command line restrict the run to those among the configured ones."""
import csv, datetime, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
CONF = os.path.join(ROOT, 'data', 'ladder', 'fight_pack.json')
LOG = os.path.join(ROOT, 'data', 'ladder', 'fight_packs.csv')
PACK_50 = 265            # item template of the 50-fight pack


def paris_day():
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo('Europe/Paris')).date().isoformat()


def listed_price(total_level):
    return round(10000 + (max(0, (total_level or 1) - 1) / 1203.0) ** 1.5 * (5000000 - 10000))


def config():
    try:
        return json.load(open(CONF))
    except FileNotFoundError:
        return {}


def bought_today(acct):
    if not os.path.exists(LOG):
        return False
    day = paris_day()
    return any(r and r[0] == day and r[1] == acct and r[2] not in ('', '0') for r in csv.reader(open(LOG)))


def buy(acct, lw=None, dry=False, log=print):
    """Buy today's pack for `acct` if it is configured, not bought yet today and within its limits.
    Returns the fights gained (0 when nothing was bought). Never raises."""
    try:
        cf = config()
        if acct not in (cf.get('accounts') or []):
            return 0
        if lw is None:
            from lw_api import LWSession
            lw = LWSession(acct)
        f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
        habs0 = f.get('habs') or 0; fights0 = f.get('fights') or 0; price = listed_price(f.get('total_level'))
        lim = cf.get('max_price') or {}; keep = cf.get('min_habs_left') or {}
        max_price = lim.get(acct, lim.get('default', 10 ** 12)); min_left = keep.get(acct, keep.get('default', 0))
        if f.get('habs_fights') or bought_today(acct):
            log('%s: fight pack already bought today' % acct); return 0
        if not f.get('buy_fights_enabled', True):
            log('%s: buying fights is not enabled on this account' % acct); return 0
        if price > max_price or habs0 - price < min_left:
            log('%s: fight pack not bought (listed %d habs, limit %d; habs %d, keep %d)' % (acct, price, max_price, habs0, min_left)); return 0
        if dry:
            log('%s: would buy 50 fights for about %d habs (habs %d, fights %d)' % (acct, price, habs0, fights0)); return 0
        r = lw.post('/market/buy-habs-quantity', item_id='50fights', quantity=1); time.sleep(0.6)
        f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
        habs1 = f.get('habs') or 0; paid = habs0 - habs1
        if paid > 0 and cf.get('retrieve', False):
            r2 = lw.post('/item/retrieve', template=PACK_50, quantity=1); time.sleep(0.6)
            r = '%s | retrieve %s' % (str(r)[:60], str(r2)[:50])
            f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
        fights1 = f.get('fights') or 0
        new = not os.path.exists(LOG)
        with open(LOG, 'a', newline='') as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(['date', 'account', 'paid', 'habs_before', 'habs_after', 'fights_before', 'fights_after', 'response'])
            w.writerow([paris_day(), acct, paid, habs0, habs1, fights0, fights1, str(r)[:120]])
        packs = sum(p.get('quantity') or 0 for p in f.get('fight_packs') or [] if p.get('template') == PACK_50)
        log('%s: fight pack %s - paid %d habs (listed %d), fights %d -> %d, packs in stock %d, habs left %d' % (
            acct, 'bought' if paid > 0 else 'NOT bought (%s)' % str(r)[:100], paid, price, fights0, fights1, packs, habs1))
        return max(0, fights1 - fights0)
    except Exception as ex:
        log('%s: fight pack purchase failed: %s' % (acct, ex)); return 0


def free_fights(lw):
    """Fights a nightly may spend: all of them, or only the free ones while the config says the bought ones are
    kept ("spend_bought": false). Paid fights are the last the server spends."""
    f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
    fights = int(f.get('fights') or 0)
    if config().get('spend_bought', True):
        return fights
    return max(0, fights - min(fights, int(f.get('bought_fights') or 0)))


if __name__ == '__main__':
    if '--stock' in sys.argv:
        from lw_api import LWSession
        for acct in (config().get('accounts') or []):
            f = LWSession(acct).get('/farmer/get-from-token'); f = f.get('farmer', f)
            fights = int(f.get('fights') or 0); paid = min(fights, int(f.get('bought_fights') or 0))
            packs = sum(p.get('quantity') or 0 for p in f.get('fight_packs') or [] if p.get('template') == PACK_50)
            print('%-12s packs of 50 in the inventory: %d | fights in the pool: %d free + %d paid | habs %d' % (acct, packs, fights - paid, paid, f.get('habs') or 0))
        raise SystemExit
    dry = '--dry-run' in sys.argv; names = [a for a in sys.argv[1:] if not a.startswith('--')]
    for acct in (names or (config().get('accounts') or [])):
        buy(acct, dry=dry)
