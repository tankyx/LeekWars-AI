"""phase0.py: race vs value model, offline, on real fights (docs/v11_race_eval_design.md, section 7, phase 0).

    python3 tools/race/phase0.py <dir of fight jsons> [--limit N] [--n0 2] [--tag name]

Replays each 1v1 fight (positions, life, max life, effects, cooldowns), samples every turn start of either main
leek, and scores it with
  - vnet:     the live V11 value model (V11/v11.py, v1 features from tools/value_dataset)
  - life:     our life fraction minus theirs (rank-only baseline)
  - race:     race_core with the kit prior
  - race_sh:  the same, both sides casting ready shields
  - race_obs: kit prior blended with what each side has done so far in this fight (n0 pseudo-turns)
Metrics per scorer: AUC (wins vs losses), Brier and log loss against 1 / 0.5 / 0, by turn bucket.
Writes the samples to data/race/phase0_<tag>.jsonl.
"""
import argparse, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import race_core as rc
import value_dataset as v1
from value_dataset import Geometry

DALL = json.load(open(os.path.join(ROOT, 'data', 'lw_data_all.json')))['data']
CHIP = {int(k): v for k, v in DALL['chips'].items()}
CHIP_TPL = {v['template']: v for v in DALL['chips'].values()}
WPN_ITEM = {v['item']: v for v in DALL['weapons'].values()}
WPN_ID = {v['id']: v for v in DALL['weapons'].values()}


def load_vnet():
    src = open(os.path.join(ROOT, 'V11', 'v11.py')).read().splitlines()
    a = next(i for i, l in enumerate(src) if l.startswith('# ---- 05_value_data'))
    b = next(i for i, l in enumerate(src) if l.startswith('# ---- 10_items'))
    c = next(i for i, l in enumerate(src) if l.startswith('# ---- 40_value'))
    d = next(i for i, l in enumerate(src) if l.startswith('# ---- 50_sim'))
    g = {}
    exec('import math\n' + '\n'.join(src[a:b] + src[c:d]), g)
    return g['value'], len(g['VN_MU'])


def item(info, weapon):
    return {'name': info['name'], 'cost': info['cost'], 'cd': max(0, info.get('cooldown') or 0) if not weapon else 0,
            'uses': max(0, info.get('max_uses') or 0), 'minr': info['min_range'], 'maxr': info['max_range'],
            'weapon': weapon, 'fx': [(e['id'], e['value1'], e['value2'], e.get('turns') or 0) for e in info['effects']]}


def kit_of(l):
    eq = l.get('equipment') or {}
    out = []
    for c in eq.get('chips') or []:
        info = CHIP.get(c)
        if info:
            out.append(item(info, False))
    for w in eq.get('weapons') or []:
        info = WPN_ITEM.get(w) or WPN_ID.get(w)
        if info:
            out.append(item(info, True))
    return out


def side_state(e, effects, cds, kit, l, scale=None):
    S = {'life': float(max(0, e['hp'])), 'max': float(max(1, e['max'])), 'tp': l.get('tp', 18), 'mp': l.get('mp', 6),
         'str': l.get('strength', 0), 'mag': l.get('magic', 0), 'wis': l.get('wisdom', 0), 'res': l.get('resistance', 0),
         'rel': [], 'abs': [], 'psn': [], 'hot': [], 'shk': [], 'cd': dict(cds), 'kit': kit, 'scale': scale or {}}
    for tgt, typ, val, left, caster in effects.values():
        if tgt != e['id']:
            continue
        left = min(left, 64)
        if typ in (5, 54): S['rel'].append([val, left])
        elif typ in (6, 37): S['abs'].append([val, left])
        elif typ == 13: S['psn'].append([val, left])
        elif typ == 2: S['hot'].append([val, left])
        elif typ == 18: S['shk'].append([val, left])
        elif typ in (3, 38): S['str'] += val     # buffs / stat shackles live in the stats while they last
        elif typ == 39: S['mag'] += val
        elif typ in (21, 42): S['res'] += val
        elif typ in (22, 44): S['wis'] += val
        elif typ in (8, 32): S['tp'] += val
        elif typ in (7, 31): S['mp'] += val
        elif typ == 19: S['str'] -= val
        elif typ == 24: S['mag'] -= val
    return S


EQ = {}
USE_SEEN = False      # kits from the items used in the fight: off (win / loss bias), current kits instead


def replay(f):
    d = f.get('data') or {}
    leeks = d.get('leeks') or []
    mains = [l for l in leeks if not l.get('summon')]
    if len(mains) != 2 or mains[0].get('team') == mains[1].get('team') or not d.get('actions'):
        return []
    geo = Geometry(obstacles=(d.get('map') or {}).get('obstacles') or {})
    winner = f.get('winner')
    ent = {}
    for l in leeks:
        ent[l['id']] = {'id': l['id'], 'team': l.get('team'), 'cell': l.get('cellPos'), 'hp': l.get('life', 1),
                        'max': max(1, l.get('life', 1)), 'alive': not l.get('summon'), 'summon': bool(l.get('summon')),
                        'l': l, 'burn': 0, 'kit': (0, 0.0, 0.0, 0.0)}
    ids = [m['id'] for m in mains]
    kits = {m['id']: kit_of(m) for m in mains}
    eqp = os.path.join(ROOT, 'data', 'race', 'ladder_equip.json')
    if not EQ and os.path.exists(eqp):
        EQ.update(json.load(open(eqp)))
    byname = {l.get('name'): l.get('id') for k in ('leeks1', 'leeks2') for l in (f.get(k) or [])}
    for m in mains:
        e = EQ.get(str(byname.get(m.get('name'))))
        if not kits[m['id']] and e:
            # no equipment in the fight file (ladder crawl): the leek's current kit, fetched by ladder_equip.py
            kits[m['id']] = [item(CHIP_TPL[c], False) for c in e['chips'] if c in CHIP_TPL] + \
                            [item(WPN_ITEM[w], True) for w in e['weapons'] if w in WPN_ITEM]
        if not kits[m['id']] and USE_SEEN:
            # last resort: the items the leek uses in this fight (biased: a leek that heals is one being beaten)
            seen = {}; cur_ = None
            for act in d['actions']:
                if not isinstance(act, list) or not act:
                    continue
                if act[0] == 7:
                    cur_ = act[1]
                elif cur_ == m['id'] and act[0] == 12 and len(act) > 1:
                    info = CHIP_TPL.get(act[1]) or CHIP.get(act[1])
                    if info: seen[('c', info['name'])] = item(info, False)
                elif cur_ == m['id'] and act[0] == 13 and len(act) > 1:
                    info = WPN_ID.get(act[1]) or WPN_ITEM.get(act[1])
                    if info: seen[('w', info['name'])] = item(info, True)
            kits[m['id']] = list(seen.values())
    names = {m['id']: {it['name'] for it in kits[m['id']]} for m in mains}
    for m in mains:
        ent[m['id']]['kit'] = v1.kit_stats(names[m['id']], m)
    effects = {}; cds = {i: {} for i in ids}
    obs = {i: {'turns': 0, 'dir': 0.0, 'psn': 0.0, 'heal': 0.0} for i in ids}
    out = []; cur = None; T = 1
    for act in d['actions']:
        if not isinstance(act, list) or not act:
            continue
        c = act[0]
        if c == 6:
            T = act[1]
        elif c == 7:
            cur = act[1]
            for k in [k for k, e in effects.items() if e[4] == cur]:
                effects[k][3] -= 1
                if effects[k][3] <= 0:
                    effects.pop(k)
            if cur in cds:
                for n in cds[cur]:
                    cds[cur][n] = max(0, cds[cur][n] - 1)
            if cur in ids and ent[ids[0]]['alive'] and ent[ids[1]]['alive']:
                me = cur; op = ids[1] if cur == ids[0] else ids[0]
                x = v1.snapshot(T, me, op, ent, effects, geo)
                try:
                    dist = geo.dist(ent[me]['cell'], ent[op]['cell'])
                except Exception:
                    dist = None
                out.append(dict(T=T, me=me, op=op, x=x, dist=dist,
                                A=side_state(ent[me], effects, cds[me], kits[me], ent[me]['l']),
                                B=side_state(ent[op], effects, cds[op], kits[op], ent[op]['l']),
                                oa=dict(obs[me]), ob=dict(obs[op]),
                                hpa=ent[me]['hp'] / ent[me]['max'], hpb=ent[op]['hp'] / ent[op]['max']))
                obs[me]['turns'] += 1
        elif c == 10 and len(act) > 2 and act[1] in ent:
            ent[act[1]]['cell'] = act[2]
        elif c == 12 and cur in cds:
            info = CHIP_TPL.get(act[1])
            if info and (info.get('cooldown') or 0) > 0:
                cds[cur][info['name']] = info['cooldown']
            if info and info['name'] in ('teleportation', 'jump') and len(act) > 2:
                ent[cur]['cell'] = act[2]
        elif c == 9 and len(act) > 3:
            if act[2] in ent:
                ent[act[2]]['alive'] = True; ent[act[2]]['cell'] = act[3]
            else:
                ent[act[2]] = {'id': act[2], 'team': ent.get(act[1], {}).get('team'), 'cell': act[3], 'hp': 1, 'max': 1,
                               'alive': True, 'summon': True, 'l': {}, 'burn': 0, 'kit': (0, 0.0, 0.0, 0.0)}
        elif c in (101, 108, 109, 110) and len(act) > 2 and act[1] in ent:
            e = ent[act[1]]; e['hp'] -= act[2]
            if c == 101 and cur in ids and act[1] in ids and act[1] != cur:
                obs[cur]['dir'] += act[2]
        elif c == 107 and len(act) > 2 and act[1] in ent:
            e = ent[act[1]]; e['max'] = max(1, e['max'] - act[2]); e['hp'] = min(e['hp'], e['max'])
        elif c == 103 and len(act) > 2 and act[1] in ent:
            e = ent[act[1]]; e['hp'] = min(e['max'], e['hp'] + act[2])
            if cur in ids and act[1] == cur:
                obs[cur]['heal'] += act[2]
        elif c in (104, 112) and len(act) > 2 and act[1] in ent:
            e = ent[act[1]]; e['max'] += act[2]; e['hp'] += act[2] if c == 104 else 0
        elif c == 5 and len(act) > 1 and act[1] in ent:
            ent[act[1]]['alive'] = False
            for k in [k for k, e in effects.items() if e[0] == act[1]]:
                effects.pop(k)
        elif c in (301, 302) and len(act) > 7:
            left = act[7] if (act[7] and act[7] > 0) else (10 ** 6 if act[7] == -1 else 1)
            effects[act[2]] = [act[4], act[5], act[6] or 0, left, cur]
            if act[5] == 13 and cur in ids and act[4] in ids and act[4] != cur:
                obs[cur]['psn'] += (act[6] or 0) * min(left, 64)
        elif c == 14 and len(act) > 2 and act[1] in effects:
            effects[act[1]][2] += act[2]
        elif c == 304 and len(act) > 2 and act[1] in effects:
            effects[act[1]][2] = act[2]
        elif c == 303 and len(act) > 1:
            effects.pop(act[1], None)
        elif c == 307 and len(act) > 1:
            for k in [k for k, e in effects.items() if e[0] == act[1] and e[1] == 13]:
                effects.pop(k)
    for s in out:
        mt = ent[s['me']]['team']
        s['y'] = 0.5 if not winner else (1.0 if winner == mt else 0.0)
        s['fid'] = f['id']
    return out


def scale_from(prior_acc, prior_turns, o, n0):
    """observed / prior output, blended with n0 pseudo-turns of the prior (design 5.2)."""
    sc = {}
    n = o['turns']
    for k in ('dir', 'psn', 'heal'):
        p = prior_acc[k] / max(1.0, prior_turns)
        if p <= 1e-6:
            sc[k] = 1.0; continue
        blended = (n0 * p + o[k]) / (n0 + n)
        sc[k] = max(0.05, min(5.0, blended / p))
    return sc


RAW = ('ta', 'tb', 'L', 'var_a', 'var_b', 'dealt_a', 'dealt_b', 'plies')


def raw(info):
    return {k: info[k] for k in RAW}


def auc(pairs):
    pos = sum(1 for s, y in pairs if y == 1.0); neg = sum(1 for s, y in pairs if y == 0.0)
    if not pos or not neg:
        return float('nan')
    allv = sorted((s, y) for s, y in pairs if y in (0.0, 1.0))
    sp = 0.0; i = 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + j + 1) / 2.0
        sp += avg * sum(1 for k in range(i, j) if allv[k][1] == 1.0)
        i = j
    return (sp - pos * (pos + 1) / 2.0) / (pos * neg)


def run(a):
    value, nmu = load_vnet()
    files = sorted(os.listdir(a.dir))
    if a.limit:
        files = files[:a.limit]
    os.makedirs(os.path.join(ROOT, 'data', 'race'), exist_ok=True)
    outp = open(os.path.join(ROOT, 'data', 'race', 'phase0_%s.jsonl' % a.tag), 'w')
    rows = []; bad = 0
    for fi, fn in enumerate(files):
        try:
            f = json.load(open(os.path.join(a.dir, fn)))
            f = f.get('fight', f) if 'data' not in f else f
            samples = replay(f)
        except Exception:
            bad += 1; continue
        for s in samples[::a.every]:
            T, A, B = s['T'], s['A'], s['B']
            r = dict(fid=s['fid'], T=T, y=s['y'], vnet=value(s['x'][:nmu]), life=s['hpa'] - s['hpb'])
            i0 = rc.race(A, B, T, dist=s['dist'])
            r['race'] = raw(i0)
            r['race_sh'] = raw(rc.race(A, B, T, dist=s['dist'], pol={'shield': True}))
            ta = max(1.0, (i0['plies']) / 2.0)
            A2 = dict(A); B2 = dict(B)
            A2['scale'] = scale_from(i0['acc_a'], ta, s['oa'], a.n0)
            B2['scale'] = scale_from(i0['acc_b'], ta, s['ob'], a.n0)
            r['race_obs'] = raw(rc.race(A2, B2, T, dist=s['dist']))
            rows.append(r); outp.write(json.dumps(r) + '\n')
        if (fi + 1) % 500 == 0:
            print('  %d/%d fights, %d samples' % (fi + 1, len(files), len(rows)), flush=True)
    outp.close()
    print('fights %d (unreadable %d), samples %d' % (len(files), bad, len(rows)))
    return rows


RACES = ('race', 'race_sh', 'race_obs')
KS = (0.0, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)


def ll(p, y):
    p = min(1 - 1e-4, max(1e-4, p))
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


def fit_k(rows, key):
    best = None
    for k in KS:
        L = sum(ll(rc.expected(r[key], k), r['y']) for r in rows) / len(rows)
        if best is None or L < best[1]:
            best = (k, L)
    return best[0]


def report(rows, ks):
    buckets = [('all', 0, 99), ('T1-3', 0, 3), ('T4-8', 4, 8), ('T9-15', 9, 15), ('T16+', 16, 99)]
    print('k (spread) per race variant:', ks)
    hdr = ['vnet', 'life'] + list(RACES)
    print('%-7s %7s  ' % ('bucket', 'n') + '  '.join('%-24s' % h for h in hdr))
    for name, lo, hi in buckets:
        R = [r for r in rows if lo <= r['T'] <= hi]
        if not R:
            continue
        cells = []
        for h in hdr:
            if h in RACES:
                sc = [rc.expected(r[h], ks[h]) for r in R]
            else:
                sc = [r[h] for r in R]
            au = auc(list(zip(sc, [r['y'] for r in R])))
            if h == 'life':
                cells.append('AUC %.3f' % au); continue
            br = sum((p - r['y']) ** 2 for p, r in zip(sc, R)) / len(R)
            lg = sum(ll(p, r['y']) for p, r in zip(sc, R)) / len(R)
            cells.append('AUC %.3f Br %.3f LL %.3f' % (au, br, lg))
        print('%-7s %7d  ' % (name, len(R)) + '  '.join('%-24s' % c for c in cells))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir', nargs='?'); ap.add_argument('--limit', type=int, default=0); ap.add_argument('--n0', type=float, default=2.0)
    ap.add_argument('--tag', default='run'); ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--load', help='evaluate a saved phase0_<tag>.jsonl instead of replaying')
    ap.add_argument('--fit', help='saved jsonl to fit the spread k on (default: the evaluated set itself)')
    a = ap.parse_args()
    load = lambda p: [json.loads(l) for l in open(p)]
    rows = load(a.load) if a.load else run(a)
    fit_rows = load(a.fit) if a.fit else rows
    ks = {h: fit_k(fit_rows, h) for h in RACES}
    report(rows, ks)


if __name__ == '__main__':
    main()
