"""reply_gap.py <dump dir> <arm stem>: where the enemy-reply prediction misses (local solo fights, REPLY_LOG builds).

For each of our turns T with a 'V10R T<T> ... [items] dmg X' line, the enemy turn that follows is read from the action
log (damage on our leek = entity 0 during enemy entities' turns, + the poison tick at the start of our next turn;
returns / self damage during our own turn are left out). Per turn: real - predicted, split by what the enemy did:
  buff_dmg   cast a damage buff first (STR / AGI / TP / power, raw or not) - the reply model applies offensive items only
  more_items used more attacking item casts than the predicted pack
  other_item used an attacking item the prediction did not list
  summons    damage by their summons (the reply model is the enemy leek only)
  crit       critical hits (result code 2 on the use action): damage x 0.3/1.3 of each crit hit counted as crit excess
  pred_zero  prediction 0 but they hit us (reach / movement miss)
Prints the gap totals per flag (turns can carry several flags) and the turns with the largest misses."""
import json, glob, os, re, sys, collections, statistics
d_, arm = sys.argv[1], sys.argv[2]
it = json.load(open('data/ait/data_all.json'))['data']
v = lambda k: (it[k].values() if isinstance(it[k], dict) else it[k])
CT = {x['template']: x for x in v('chips')}; WT = {x['template']: x for x in v('weapons')}
DMG_BUFF = {3, 4, 8, 32, 38, 41, 52}       # STR, AGI, TP buffs; raw TP, STR, AGI, power
ATTACK = {1, 13, 30, 26, 27}               # damage, poison, nova, vulnerability
def kinds(x):
    return {e['id'] for e in x.get('effects', [])}
rows = []
for p in sorted(glob.glob(d_ + '/*.json')):
    b = os.path.basename(p)
    if not b.startswith(arm + '_'):
        continue
    r = json.load(open(p)); F = r.get('fight') or {}
    A = F.get('actions') or (F.get('data') or {}).get('actions') or []
    leeks = F.get('leeks') or (F.get('data') or {}).get('leeks') or []
    summ = {l['id'] for l in leeks if l.get('summon')}
    pred = {}
    for m in re.finditer(r'V10R T(\d+) .*? \[([^\]]*)\] dmg (-?[\d.]+)', json.dumps(r.get('logs'))):
        pred[int(m.group(1))] = (float(m.group(3)), [s for s in m.group(2).split(' ') if s])
    # walk: our turn index t; enemy turns after it collect into seg[t]
    seg = collections.defaultdict(lambda: {'dmg': 0, 'sum': 0, 'casts': [], 'crit': 0.0, 'buff': False, 'pois': 0})
    cur = None; t = 0; held = {}; last_use = None; ours_started = False
    for a in A:
        c = a[0]
        if c == 7:
            cur = a[1]
            if cur == 0:
                t += 1; ours_started = False
            last_use = None
        elif c == 13:
            held[cur] = a[1]
        elif c in (12, 16) and cur not in (0, None):
            x = CT.get(a[1]) if c == 12 else WT.get(held.get(cur))
            if x is not None:
                k = kinds(x); S = seg[t]
                if k & DMG_BUFF and not (k & ATTACK):
                    S['buff'] = True
                if k & ATTACK:
                    S['casts'].append(x['name'])
                res = a[3] if c == 12 and len(a) > 3 else (a[2] if c == 16 and len(a) > 2 else 1)
                last_use = (res == 2)
        elif c in (12, 16) and cur == 0:
            ours_started = True
        elif c in (101, 107) and a[1] == 0 and cur not in (0, None):
            S = seg[t]
            if cur in summ:
                S['sum'] += a[2]
            else:
                S['dmg'] += a[2]
                if last_use:
                    S['crit'] += a[2] * 0.3 / 1.3
        elif c == 110 and a[1] == 0 and cur == 0 and not ours_started:
            seg[t - 1]['pois'] += a[2]     # tick at the start of our turn t = after the enemy turn of t-1
    for T, (pv, items) in pred.items():
        S = seg.get(T)
        if S is None:
            continue
        real = S['dmg'] + S['sum'] + S['pois']
        names = [n.replace('chip_', '').replace('weapon_', '') for n in items]
        fl = []
        if S['buff']:
            fl.append('buff_dmg')
        if len(S['casts']) > len(names):
            fl.append('more_items')
        if any(cn not in names for cn in S['casts']):
            fl.append('other_item')
        if S['sum'] > 0:
            fl.append('summons')
        if S['crit'] > 0:
            fl.append('crit')
        if pv <= 0 and real > 0:
            fl.append('pred_zero')
        rows.append(dict(f=b, T=T, pred=pv, real=real, gap=real - pv, fl=fl, casts=S['casts'], items=names,
                         crit=S['crit'], summ=S['sum'], buff=S['buff']))
n = len(rows)
print('%s: %d reply turns, predicted %.0f real %.0f, mean gap (real - pred) %.0f' % (
    arm, n, statistics.mean(r['pred'] for r in rows), statistics.mean(r['real'] for r in rows), statistics.mean(r['gap'] for r in rows)))
print('crit excess (luck) per turn %.0f | summon damage per turn %.0f' % (sum(r['crit'] for r in rows) / n, sum(r['summ'] for r in rows) / n))
print('%-12s %6s %10s %10s' % ('flag', 'turns', 'sum gap', 'gap/turn'))
for fl in ('buff_dmg', 'more_items', 'other_item', 'summons', 'crit', 'pred_zero', 'none'):
    rs = [r for r in rows if (fl in r['fl']) or (fl == 'none' and not r['fl'])]
    if rs:
        print('%-12s %6d %10.0f %10.0f' % (fl, len(rs), sum(r['gap'] for r in rs), sum(r['gap'] for r in rs) / len(rs)))
print('total gap %.0f' % sum(r['gap'] for r in rows))
print('-- largest under-predictions')
for r in sorted(rows, key=lambda r: -r['gap'])[:12]:
    print('  %-40s T%-2d pred %5.0f real %5.0f | %s | pred %s | real %s' % (r['f'][:40], r['T'], r['pred'], r['real'], ','.join(r['fl']), r['items'], r['casts']))
