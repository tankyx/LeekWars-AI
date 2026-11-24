"""cmp_r1.py: round 1 (1 v 1, same leek both sides): what we do vs what the opponent does, per fight, grouped by the
opponent's final rank. Uses the saved fights of nights 2-4 (build ait_n2). Fights with a server cut are left out."""
import sys, json, re, time, os, collections, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
da = json.load(open(S + 'data_all.json')); da = da.get('data', da)
CT = {c.get('template', c['id']): c for c in da['chips'].values()}
WT = {w.get('template', w['id']): w for w in da['weapons'].values()}
rank = {x['farmer']: x['position'] for x in json.load(open(S + 'results_7_4_all.json'))['rows']}
lw = None


def fetch(path):
    global lw
    if lw is None: lw = LWSession('main')
    for i in range(6):
        try:
            return lw.get(path)
        except Exception:
            time.sleep(1.5 * (i + 1))
    raise SystemExit('cannot fetch ' + path)


def xy(c):
    y = c // 35; x = c % 35
    return (y + x, y - x) if x < 18 else (y + (x - 18) + 1, y - (x - 18))


def dist(a, b):
    ax, ay = xy(a); bx, by = xy(b)
    return abs(ax - bx) + abs(ay - by)


fights = []
for night in (2, 3, 4):
    D = S + 'warm_7_%d/' % night; os.makedirs(D, exist_ok=True)
    for f in json.load(open(S + 'myfights_7_%d.json' % night))['fights']:
        p = D + '%d.json' % f['id']
        if os.path.exists(p):
            d = json.load(open(p))
        else:
            ft = fetch('/fight/get/%d' % f['id']); ft = ft.get('fight', ft)
            d = {'fight': ft, 'logs': fetch('/fight/get-logs/%d' % f['id'])}
            json.dump(d, open(p, 'w')); time.sleep(0.3)
        d['night'] = night; fights.append(d)

rows = []; turnrows = []
for d in fights:
    ft = d['fight']; data = ft['data']; L = {l['id']: l for l in data['leeks']}
    me = next(l for l in data['leeks'] if l.get('farmer') == 18035 and not l['summon'])
    op = next(l for l in data['leeks'] if l.get('farmer') != 18035 and not l['summon'])
    logs = json.dumps(d['logs'])
    if 'too_much_ops' in logs:
        continue
    side = {me['id']: 'us', op['id']: 'op'}
    team_side = {me['team']: 'us', op['team']: 'op'}
    pos = {l['id']: l['cellPos'] for l in data['leeks']}
    M = {s: collections.Counter() for s in ('us', 'op')}
    chips = {s: collections.Counter() for s in ('us', 'op')}
    held = {}; cur = None; turn = 1; tp_turn = collections.defaultdict(int)
    taken = collections.defaultdict(int)       # (turn, 'us'/'op') -> direct+poison damage the LEEK of that side took in that game turn
    endd = {}
    for a in data['actions']:
        c = a[0]
        if c == 6: turn = a[1]
        elif c == 7:
            cur = a[1]
            if cur in side: M[side[cur]]['turns'] += 1
        elif c == 9:
            pos[a[2]] = a[3]
            if cur in side: M[side[cur]]['summons'] += 1
        elif c == 10:
            pos[a[1]] = a[2]
            if a[1] in side: M[side[a[1]]]['mp'] += len(a[3])
        elif c == 13 and cur in side:
            held[cur] = a[1]; tp_turn[(turn, side[cur])] += 1
        elif c == 12 and cur in side:
            ch = CT.get(a[1]); s = side[cur]
            if ch:
                tp_turn[(turn, s)] += ch['cost']; chips[s][ch['name']] += 1
        elif c == 16 and cur in side:
            w = WT.get(held.get(cur)); s = side[cur]
            if w:
                tp_turn[(turn, s)] += w['cost']; chips[s][w['name']] += 1
        elif c in (101, 107, 108, 110):
            tgt = a[1]; amt = a[2]
            if tgt not in L: continue
            ts = team_side[L[tgt]['team']]; src = 'op' if ts == 'us' else 'us'
            is_leek = tgt in side
            if c == 108:
                M[ts]['self_return'] += amt
                continue
            kind = {101: 'direct', 110: 'poison', 107: 'nova'}[c]
            if c == 101:
                by = 'leek' if cur in side else 'bulb'
                key = '%s_%s_on_%s' % (kind, by, 'leek' if is_leek else 'bulb')
            else:
                key = '%s_on_%s' % (kind, 'leek' if is_leek else 'bulb')
            M[src][key] += amt
            if is_leek and c != 107: taken[(turn, ts)] += amt
            if is_leek and c == 101 and 'first_hit' not in M[src]: M[src]['first_hit'] = turn
        elif c == 103 and a[1] in side:
            M[side[a[1]]]['heal'] += a[2]
        elif c == 8 and a[1] in side:
            endd[(turn, side[a[1]])] = dist(pos[me['id']], pos[op['id']])
        elif c == 5 and a[1] in L and L[a[1]]['summon']:
            M[team_side[L[a[1]]['team']]]['bulbs_lost'] += 1
    w = ft.get('winner'); res = 'draw' if w in (0, None, -1) else ('win' if w == me['team'] else 'loss')
    r = dict(fid=ft['id'], night=d['night'], opp=op['name'], rank=rank.get(op.get('farmer'), 99), res=res, turns=turn)
    for s in ('us', 'op'):
        m = M[s]; t = max(1, m['turns'])
        r[s] = dict(m)
        r[s]['tp_used'] = sum(v for (tt, ss), v in tp_turn.items() if ss == s) / t
        r[s]['dmg_leek'] = m['direct_leek_on_leek'] + m['direct_bulb_on_leek'] + m['poison_on_leek']
        r[s]['end_d'] = st.mean([v for (tt, ss), v in endd.items() if ss == s and 2 <= tt <= 8] or [0])
        r[s]['chips'] = dict(chips[s])
    rows.append(r)
    # our log lines: predicted reply vs what our leek really took before our next turn
    ent = d['logs'].get('18035') or {}
    for k in sorted(ent, key=int):
        for e in ent[k]:
            t = e[2] if len(e) > 2 and isinstance(e[2], str) else ''
            m1 = re.match(r'V10 T(\d+) V=(-?[\d.]+) plans=(\d+) ops=(\d+) dealt=(-?\d+) end_d=(\S+) los=(\S+) reply=(-?\d+)', t)
            if m1:
                T = int(m1.group(1))
                # we play at game turn T; the enemy's answer lands in the rest of turn T (if we play first) or turn T+1
                first = me['id'] == next(a[1] for a in data['actions'] if a[0] == 7)
                real = taken[(T, 'us')] if first else taken[(T + 1, 'us')]
                if first:
                    # damage in turn T on us after our own turn only: bulbs/enemy act after us in that turn
                    pass
                turnrows.append(dict(fid=ft['id'], T=T, plans=int(m1.group(3)), ops=int(m1.group(4)), dealt=int(m1.group(5)),
                                     reply=int(m1.group(8)), real=real, rank=r['rank'], res=res, last=T >= turn - 0))
            m2 = re.match(r'V10X T(\d+) .*cell \d+ tp (\d+) mp (\d+)', t)
            if m2:
                turnrows.append(dict(fid=ft['id'], T=int(m2.group(1)), left_tp=int(m2.group(2)), left_mp=int(m2.group(3))))
json.dump(rows, open(S + 'cmp_r1_rows.json', 'w')); json.dump(turnrows, open(S + 'cmp_r1_turns.json', 'w'))


def grp(r):
    return 'top 10' if r['rank'] <= 10 else ('11-30' if r['rank'] <= 30 else '31+')


def mean(v):
    v = list(v); return sum(v) / len(v) if v else 0.0


print('fights without a cut: %d (nights 2-4)' % len(rows))
keys = [('turns', 'leek turns'), ('tp_used', 'TP spent per turn (of 20)'), ('dmg_leek', 'damage on the enemy leek'), ('direct_leek_on_leek', '  by the leek, direct'),
        ('direct_bulb_on_leek', '  by its bulbs'), ('poison_on_leek', '  poison'), ('nova_on_leek', 'max life removed (nova)'),
        ('direct_leek_on_bulb', 'damage spent on enemy bulbs (leek)'), ('summons', 'summons'), ('bulbs_lost', 'bulbs lost'), ('heal', 'heal'),
        ('first_hit', 'first hit on the leek (turn)'), ('end_d', 'distance at end of turn (turns 2-8)'), ('mp', 'cells walked')]
for g in ('top 10', '11-30', '31+'):
    rs = [r for r in rows if grp(r) == g]
    if not rs: continue
    print('\n== opponents ranked %s: %d fights, %d W / %d D / %d L, mean length %.1f turns' % (
        g, len(rs), sum(r['res'] == 'win' for r in rs), sum(r['res'] == 'draw' for r in rs), sum(r['res'] == 'loss' for r in rs), mean(r['turns'] for r in rs)))
    print('   %-38s %9s %9s' % ('per fight', 'us', 'them'))
    for k, lab in keys:
        print('   %-38s %9.1f %9.1f' % (lab, mean(r['us'].get(k, 0) for r in rs), mean(r['op'].get(k, 0) for r in rs)))
    cu = collections.Counter(); co = collections.Counter()
    for r in rs:
        cu.update(r['us']['chips']); co.update(r['op']['chips'])
    names = sorted(set(cu) | set(co), key=lambda n: -(cu[n] + co[n]))
    print('   uses per fight (us / them): ' + ', '.join('%s %.1f/%.1f' % (n, cu[n] / len(rs), co[n] / len(rs)) for n in names))
tr = [t for t in turnrows if 'reply' in t]
print('\nour turns with a log line: %d' % len(tr))
for lab, sel in (('all', tr), ('vs top 10', [t for t in tr if t['rank'] <= 10]), ('vs 11-30', [t for t in tr if 10 < t['rank'] <= 30]), ('vs 31+', [t for t in tr if t['rank'] > 30])):
    if not sel: continue
    z = [t for t in sel if t['reply'] == 0]
    print('  %-10s n %4d | predicted reply mean %5.0f, real damage taken next %5.0f | predicted 0 on %2.0f%% of turns, real then %4.0f | plans median %d, ops median %d' % (
        lab, len(sel), mean(t['reply'] for t in sel), mean(t['real'] for t in sel), 100.0 * len(z) / len(sel), mean(t['real'] for t in z),
        st.median(t['plans'] for t in sel), st.median(t['ops'] for t in sel)))
lt = [t for t in turnrows if 'left_tp' in t]
print('TP left unused at the end of our turn: mean %.1f, turns with 5+ left: %.0f%%' % (mean(t['left_tp'] for t in lt), 100.0 * sum(t['left_tp'] >= 5 for t in lt) / max(1, len(lt))))
