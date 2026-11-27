"""selforder_stats.py <dump dir> <arm A file stem> <arm B file stem>: hard stats of a local solo A/B (LW_DUMP_FULL dumps).

Per arm and leek, per fight: max life gained (vitality, action 104), heals on self (103), damage dealt to the enemy
leek (101 + 107), damage taken (101 + 107 + 110), turns, result, and the share of vitality casts made with the WIS
buff (knowledge) already cast in the same or the previous turn. Our leek is entity 0 (the local generator's first)."""
import json, glob, os, sys, collections, statistics
d_, A, B = sys.argv[1:4]
it = json.load(open('data/ait/data_all.json'))['data']
v = lambda k: (it[k].values() if isinstance(it[k], dict) else it[k])
CT = {x['template']: x['name'] for x in v('chips')}
VIT = {'armoring', 'elevation'}; WIS = {'knowledge'}
S = collections.defaultdict(lambda: collections.defaultdict(list))
for p in sorted(glob.glob(d_ + '/*.json')):
    b = os.path.basename(p)
    arm = max([x for x in (A, B) if b.startswith(x + '_')], key=len, default=None)    # lad_main_ is a prefix of lad_main_so_
    if arm is None:
        continue
    leek = b[len(arm) + 1:].split('_')[0]
    r = json.load(open(p)); F = r.get('fight') or {}
    acts = F.get('actions') or (F.get('data') or {}).get('actions') or []
    if not acts:
        continue
    st = collections.Counter(); cur = None; turn = 0; wis_turn = -9; vit_n = 0; vit_w = 0
    for a in acts:
        c = a[0]
        if c == 6:
            turn = a[1]
        elif c == 7:
            cur = a[1]
        elif c == 12 and cur == 0:
            n = CT.get(a[1], '')
            if n in WIS:
                wis_turn = turn
            elif n in VIT:
                vit_n += 1; vit_w += 1 if turn - wis_turn <= 1 else 0
        elif c == 104 and a[1] == 0:
            st['vitality'] += a[2]
        elif c == 103 and a[1] == 0:
            st['heal'] += a[2]
        elif c in (101, 107):
            if a[1] == 0:
                st['taken'] += a[2]
            elif cur == 0:
                st['dealt'] += a[2]
        elif c == 110 and a[1] == 0:
            st['taken'] += a[2]
    w = r.get('winner')
    st['win'] = 1 if w == 0 else 0; st['draw'] = 1 if w not in (0, 1) else 0; st['turns'] = turn
    st['vit_casts'] = vit_n; st['vit_with_wis'] = vit_w
    for k in ('win', 'draw', 'vitality', 'heal', 'dealt', 'taken', 'turns', 'vit_casts', 'vit_with_wis'):
        S[(arm, leek)][k].append(st[k]); S[(arm, '*')][k].append(st[k])
K = ('win', 'draw', 'vitality', 'heal', 'dealt', 'taken', 'turns', 'vit_casts', 'vit_with_wis')
print('%-26s %3s ' % ('', 'n') + ' '.join('%12s' % k for k in K))
for key in sorted(S, key=lambda x: (x[1], x[0])):
    s = S[key]; n = len(s['win'])
    row = []
    for k in K:
        m = statistics.mean(s[k]); se = statistics.stdev(s[k]) / n ** 0.5 if n > 1 else 0
        row.append(('%5.2f(%4.2f)' % (m, se)) if k in ('win', 'draw') else ('%6.0f(%4.0f)' % (m, se)))
    print('%-26s %3d ' % ('%s %s' % key, n) + ' '.join('%12s' % x for x in row))
