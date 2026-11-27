"""r4_read.py <dir> [...]: round 4 team fights with turrets (6 v 6 of random farmers, one leek each): per fight our
result, the build we played, how it ended (turret / all leeks / draw), our damage by target kind, errors and cuts;
totals at the end. Reads {fight, logs} files (br_test.py, night downloads)."""
import json, glob, sys, collections
ME = 'Brocanteur'
BUILD = {694: 'mage', 1194: 'agi'}


def build_of(l):
    if l['life'] in BUILD:
        return BUILD[l['life']]
    return 'healer' if l.get('weapon') == 60 or l.get('hat') == 30 else 'tank'


tot = collections.Counter(); dm = collections.Counter(); by_b = collections.defaultdict(collections.Counter)
for d_ in sys.argv[1:]:
    for p in sorted(glob.glob(d_ + '/*.json')):
        try:
            d = json.load(open(p)); ft = d['fight']; D = ft['data']; A = D['actions']
        except Exception:
            continue
        ent = {l['id']: l for l in D['leeks']}
        mine = [l for l in D['leeks'] if l['name'] == ME]
        if not mine:
            continue
        me = mine[0]; team = me['team']
        tur = {l['team']: l['id'] for l in D['leeks'] if l.get('type') == 2}
        dead = [a[1] for a in A if a[0] == 5]
        turn = max([a[1] for a in A if a[0] == 6] or [0])
        w = ft.get('winner')
        res = 'W' if w == team else ('D' if w == 0 else 'L')
        how = 'draw' if w not in (1, 2) else ('turret' if tur.get(3 - w) in dead else 'leeks')
        c = collections.Counter(); cur = None
        for a in A:
            if a[0] == 7:
                cur = a[1]
            elif a[0] in (101, 107, 110) and cur == me['id'] and a[1] in ent and a[1] != me['id']:
                l = ent[a[1]]
                c[('own_' if l['team'] == team else 'foe_') + ('turret' if l.get('type') == 2 else ('bulb' if l.get('summon') else 'leek'))] += a[2]
        s = json.dumps(d.get('logs'))
        b = build_of(me)
        tot[res] += 1; tot['end ' + how] += 1; tot['our turret died'] += tur.get(team) in dead; tot['V10 errors'] += s.count('V10 error')
        tot['cuts'] += s.count('too_much_ops'); dm.update(c); by_b[b][res] += 1
        print('%d %s T%-2d %-6s %-6s %s | %s' % (ft['id'], res, turn, b, how, 'we died' if me['id'] in dead else 'alive  ', dict(c)))
n = tot['W'] + tot['D'] + tot['L']
print('fights %d: %d W / %d D / %d L, score %.3f | %s' % (n, tot['W'], tot['D'], tot['L'], (tot['W'] + 0.5 * tot['D']) / max(1, n),
      {k: v for k, v in tot.items() if k not in ('W', 'D', 'L')}))
print('our damage: %s' % dict(dm))
print('by build: %s' % {b: dict(v) for b, v in by_b.items()})
