"""night_fights.py <round id> <night> [<night> ...]: our saved fights of a tournament night (after fetch_night.py): saved to
$AIT_DIR/r<round>n<night>/<fight>.json ({fight, logs}); per night: results, cuts, errors, operations per turn, and what our
leek did (damage dealt / taken, deaths, kills, heals, per build and per item)."""
import os, sys, json, re, time, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
import kit_audit as ka
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
rid = int(sys.argv[1]); lw = LWSession('main'); ME = lw.farmer['name']
items = ka.item_table(ka.load_data(S + 'data_all.json'))
by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v['name'] for v in items.values()}
BUILD = {1742: 'tank', 1173: 'mage', 1691: 'fighter', 1309: 'summoner'}     # round 2 template, by life
for night in [int(x) for x in sys.argv[2:]]:
    D = S + 'r%dn%d/' % (rid - 6, night); os.makedirs(D, exist_ok=True)
    mf = json.load(open(S + 'myfights_%d_%d.json' % (rid, night)))
    A = collections.Counter(); U = collections.Counter(); Y = collections.defaultdict(collections.Counter); ops = []; per_build = collections.Counter()
    for h in mf.get('fights', []):
        p = D + '%d.json' % h['id']
        if os.path.exists(p):
            d = json.load(open(p))
        else:
            ft = lw.get('/fight/get/%d' % h['id']); ft = ft.get('fight', ft)
            d = {'fight': ft, 'logs': lw.get('/fight/get-logs/%d' % h['id'])}; json.dump(d, open(p, 'w')); time.sleep(0.3)
        ft = d['fight']; dd = ft.get('data') or {}
        if not dd.get('actions'):
            continue
        L = {l['id']: l for l in dd['leeks']}
        me = [l for l in dd['leeks'] if l['name'] == ME and not l.get('summon')]
        if not me:
            continue
        me = me[0]; b = BUILD.get(me['life'], '?'); per_build[b] += 1
        s = json.dumps(d['logs']); A['fights'] += 1
        A['cut'] += 'too_much_ops' in s; A['errors'] += s.count('V10 error')
        A['win' if ft.get('winner') == me['team'] else ('draw' if not ft.get('winner') else 'loss')] += 1
        ops += [int(x) for x in re.findall(r'V10K T\d+ [^"]*?ops (\d+)', s)]
        mine = {l['id'] for l in dd['leeks'] if l.get('summon') and l.get('owner') == me['id']} | {me['id']}
        cur = None; dead = set()
        for a in dd['actions']:
            c = a[0]
            if c == 7: cur = a[1]
            elif c in (101, 107, 108, 110) and a[1] in L:
                if a[1] == me['id']: A['taken'] += a[2]
                elif cur in mine and L[a[1]]['team'] != me['team']: A['dealt'] += a[2]; A['dealt_bulbs'] += a[2] * (cur != me['id'])
                elif cur == me['id'] and a[1] != me['id'] and L[a[1]]['team'] == me['team']: A['on_allies'] += a[2]
            elif c == 103 and cur == me['id'] and a[1] in L:
                A['heal_self' if a[1] == me['id'] else 'heal_others'] += a[2]
            elif c == 5 and a[1] in L:
                if a[1] == me['id']: A['died'] += 1
                elif cur in mine and L[a[1]]['team'] != me['team'] and not L[a[1]].get('summon'): A['kills'] += 1
        u, _pb, yy = ka.count_uses(dd, by_tpl, {me['id']: b})
        U.update(u)
        for k, v in yy.items(): Y[k].update(v)
    n = max(1, A['fights']); ops.sort()
    print('round %d night %d, our saved fights: %d (%s) | %d W / %d D / %d L | cut %d, V10 errors %d | ops a turn: median %.2fM, max %.2fM (%d turns)' % (
        rid, night, A['fights'], ', '.join('%s %d' % x for x in sorted(per_build.items())), A['win'], A['draw'], A['loss'], A['cut'], A['errors'],
        (ops[len(ops) // 2] if ops else 0) / 1e6, (ops[-1] if ops else 0) / 1e6, len(ops)))
    print('   per fight: damage dealt %.0f (bulbs %.0f), taken %.0f, on allies %.0f, died %d%%, kills %.2f, heal on itself %.0f, on others %.0f' % (
        A['dealt'] / n, A['dealt_bulbs'] / n, A['taken'] / n, A['on_allies'] / n, 100 * A['died'] / n, A['kills'] / n, A['heal_self'] / n, A['heal_others'] / n))
    for (b, name), v in sorted(U.items()):
        y = Y[(b, name)]; c = max(1, y['casts']); f = per_build[b]
        print('   %-9s %-18s %5.1f a fight | per use: heal %4.0f, damage %4.0f, on allies %3.0f, allies reached %.2f, no effect %d%%' % (
            b, name, v / f, y['heal'] / c, y['dmg_enemy'] / c, y['dmg_ally'] / c, y['fx_ally'] / c, 100 * y['noeff'] / c))
