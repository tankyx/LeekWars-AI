"""br_night.py: what every leek did in free-for-all fights (battle royale, AI tournament mode 3).

  br_night.py <round id> <night> [<night> ...]    our saved fights of those nights (after fetch_night.py), fetched to
                                                  $AIT_DIR/r<round-6>n<night>/<fight>.json ({fight, logs})
  br_night.py dir <dir> [<label of "us">]         a local rig directory written by br_ab.py
  br_night.py files <dir> [<dir> ...] [<name>]    saved real fights ({fight, logs}), e.g. the night's and br_test.py's

Per fight: our place (1 = last alive; leeks alive at the end share the top places), the result the site gave it, turn of
death. Then one line per group of leeks (us, leeks placed 1 / 2-3 / 4-6 / 7-10, farmers seen 3+ times): turn of the
first hit made and taken, distance to the nearest enemy at the end of its turns 1-3 and 4-8, damage dealt / taken,
kills, heal, enemies hitting it per turn, share of its casts aimed at its nearest enemy / at the weakest enemy in reach."""
import os, sys, json, re, time, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
MAP_W = 18


def cell_xy(cid):
    row, xr = divmod(cid, 2 * MAP_W - 1)
    y = row - xr % MAP_W
    return (cid - (MAP_W - 1) * y) // MAP_W, y


def dist(a, b):
    xa, ya = cell_xy(a); xb, yb = cell_xy(b)
    return abs(xa - xb) + abs(ya - yb)


def leek_rows(dd, label):
    """One dict per leek of a free-for-all fight. label: leek id -> name of its group."""
    L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
    owner = {l['id']: (l.get('owner') if l.get('summon') else l['id']) for l in dd['leeks']}
    cell = {i: l.get('cellPos') for i, l in L.items()}; life = {i: l['life'] for i, l in L.items()}
    R = {i: collections.Counter() for i in L}
    for i in L: R[i].update(n=1)
    dead = []; died = {}; turn = 1; cur = None; cast = None; hitters = collections.defaultdict(set); near = collections.defaultdict(list)
    first_hit = {}; first_taken = {}; targets = collections.defaultdict(set)

    def alive_enemies(i):
        return [j for j in L if j != i and j not in died and cell.get(j) is not None]

    def close():
        if cast is None or not cast['dmg']:
            return
        i = cast['by']; tgt = max(cast['dmg'], key=cast['dmg'].get)
        R[i]['casts'] += 1
        if cast['nearest'] is not None:
            R[i]['on_nearest'] += tgt in cast['nearest']
        if cast['weakest'] is not None:
            R[i]['on_weakest'] += tgt == cast['weakest']; R[i]['casts_w'] += 1

    for a in dd['actions']:
        c = a[0]
        if c == 6:
            turn = a[1]
        elif c == 7:
            close(); cast = None; cur = a[1]
        elif c == 10 and a[1] in cell:
            cell[a[1]] = a[2]
        elif c in (12, 16):
            close(); cast = None
            i = owner.get(cur)
            if i in L and cur == i and cell.get(i) is not None:
                en = alive_enemies(i)
                if en:
                    dm = min(dist(cell[i], cell[j]) for j in en)
                    reach = [j for j in en if dist(cell[i], cell[j]) <= 12]
                    cast = {'by': i, 'dmg': collections.Counter(), 'nearest': {j for j in en if dist(cell[i], cell[j]) == dm},
                            'weakest': min(reach, key=lambda j: life[j]) if len(reach) > 1 else None}
        elif c in (101, 107, 110) and a[1] in L:
            t = a[1]; life[t] -= a[2]; R[t]['taken'] += a[2]
            src = owner.get(cur)
            if c == 101 and src in L and src != t:
                R[src]['dealt'] += a[2]; hitters[(t, turn)].add(src); targets[src].add(t)
                first_hit.setdefault(src, turn); first_taken.setdefault(t, turn)
                if cast is not None and cast['by'] == src:
                    cast['dmg'][t] += a[2]
        elif c == 103 and a[1] in L:
            life[a[1]] += a[2]
            if owner.get(cur) == a[1]: R[a[1]]['heal'] += a[2]
        elif c == 104 and a[1] in L:
            life[a[1]] += a[2]
        elif c == 5 and a[1] in L:
            dead.append(a[1]); died[a[1]] = turn; cell[a[1]] = None
            k = owner.get(a[2]) if len(a) > 2 else owner.get(cur)
            if k in L and k != a[1]: R[k]['kills'] += 1
        elif c == 8 and a[1] in L and a[1] not in died and cell.get(a[1]) is not None:
            en = alive_enemies(a[1])
            if en: near[a[1]].append((turn, min(dist(cell[a[1]], cell[j]) for j in en)))
    close()
    alive = [i for i in L if i not in died]; out = []
    for i in L:
        r = R[i]; r['place'] = (len(alive) + 1) / 2.0 if i in alive else len(L) - dead.index(i)
        last = died.get(i, turn); r['turns'] = max(1, last)
        r['hit_turns'] = sum(len(v) for (t, _), v in hitters.items() if t == i)
        d = dict(r); d.update(id=i, label=label.get(i, '?'), died=died.get(i), first_hit=first_hit.get(i), first_taken=first_taken.get(i),
                 n_targets=len(targets[i]), alive_end=len(alive),
                 d13=[x for t, x in near[i] if t <= 3], d48=[x for t, x in near[i] if 4 <= t <= 8])
        out.append(d)
    return out, turn


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float('nan')


def table(rows, groups):
    print('%-22s %5s %6s %5s %6s %6s %6s %6s %7s %7s %6s %6s %7s %6s %6s' % ('group', 'leeks', 'place', 'win%', 'death', '1sthit', '1sttkn', 'd1-3', 'd4-8', 'dealt/t', 'taken/t', 'kills', 'hitters', 'near%', 'weak%'))
    for name, sel in groups:
        rs = [r for r in rows if sel(r)]
        if not rs: continue
        n = len(rs); tt = sum(r['turns'] for r in rs)
        casts = sum(r.get('casts', 0) for r in rs); cw = sum(r.get('casts_w', 0) for r in rs)
        print('%-22s %5d %6.2f %5.1f %6.1f %6.1f %6.1f %6.1f %7.1f %7.0f %6.0f %6.2f %7.2f %6.0f %6.0f' % (
            name[:22], n, mean([r['place'] for r in rs]), 100.0 * sum(r['place'] == 1 for r in rs) / n, mean([r['died'] for r in rs]),
            mean([r['first_hit'] for r in rs]), mean([r['first_taken'] for r in rs]),
            mean([x for r in rs for x in r['d13']]), mean([x for r in rs for x in r['d48']]),
            sum(r.get('dealt', 0) for r in rs) / tt, sum(r.get('taken', 0) for r in rs) / tt, sum(r.get('kills', 0) for r in rs) / n,
            sum(r['hit_turns'] for r in rs) / tt, 100.0 * sum(r.get('on_nearest', 0) for r in rs) / max(1, casts),
            100.0 * sum(r.get('on_weakest', 0) for r in rs) / max(1, cw)))


def report(fights, us):
    rows = []; seen = collections.Counter()
    for fid, dd, label, extra in fights:
        rs, turns = leek_rows(dd, label)
        for r in rs: r['fid'] = fid
        rows += rs
        mine = [r for r in rs if r['label'] == us]
        for r in mine[:1]:
            win = [x['label'] for x in rs if x['place'] == 1]
            print('fight %s: place %4.1f of %d, %s turn %s, %d turns, %d alive at the end, winner %s | dealt %d taken %d kills %d first hit T%s | %s' % (
                fid, r['place'], len(rs), 'died' if r['died'] else 'alive', r['died'] or '-', turns, r['alive_end'], win[0] if win else '-',
                r.get('dealt', 0), r.get('taken', 0), r.get('kills', 0), r['first_hit'], extra))
        seen.update(set(r['label'] for r in rs))
    print()
    groups = [('us (%s)' % us, lambda r: r['label'] == us), ('others', lambda r: r['label'] != us),
              ('placed 1', lambda r: r['place'] == 1), ('placed 2-3', lambda r: 1 < r['place'] <= 3),
              ('placed 4-6', lambda r: 3 < r['place'] <= 6), ('placed 7-10', lambda r: r['place'] > 6)]
    for la, n in seen.most_common():
        if la != us and n >= 3:
            groups.append((la, lambda r, la=la: r['label'] == la))
    table(rows, groups)
    # item use per 10 turns alive, by group
    import kit_audit as ka
    items = ka.item_table(ka.load_data(S + 'data_all.json'))
    by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v['name'] for v in items.values()}
    place = {(r['fid'], r['id']): r for r in rows}

    def grp(r):
        return 'us' if r['label'] == us else ('placed 1' if r['place'] == 1 else ('placed 2-3' if r['place'] <= 3 else ('placed 4-6' if r['place'] <= 6 else 'placed 7-10')))
    U = collections.Counter(); T = collections.Counter(); H = collections.Counter()
    for fid, dd, label, extra in fights:
        ids = [l['id'] for l in dd['leeks'] if not l.get('summon')]
        u, _, yy = ka.count_uses(dd, by_tpl, build={i: i for i in ids})
        for (i, n), v in u.items():
            g = grp(place[(fid, i)]); U[(g, n)] += v; H[(g, n)] += yy[(i, n)]['heal']
            if place[(fid, i)]['label'] != us and us is not None: U[('others', n)] += v; H[('others', n)] += yy[(i, n)]['heal']
        for i in ids:
            T[grp(place[(fid, i)])] += place[(fid, i)]['turns']
            if place[(fid, i)]['label'] != us and us is not None: T['others'] += place[(fid, i)]['turns']
    gs = [g for g in ('us', 'others', 'placed 1', 'placed 2-3', 'placed 4-6', 'placed 7-10') if T[g]]
    names = sorted({n for _, n in U})
    print()
    print('uses per 10 turns alive   ' + ' '.join('%11s' % g for g in gs))
    for n in names:
        print('  %-22s  ' % n + ' '.join('%11.1f' % (10.0 * U[(g, n)] / T[g]) for g in gs))
    print('  %-22s  ' % 'turns alive' + ' '.join('%11d' % T[g] for g in gs))
    return rows


if __name__ == '__main__':
    if sys.argv[1] == 'dir':
        D = sys.argv[2]; us = sys.argv[3] if len(sys.argv) > 3 else None; fights = []
        for f in sorted(os.listdir(D)):
            if re.match(r'\d+\.json$', f):
                d = json.load(open(os.path.join(D, f)))
                fights.append((f[:-5], d, {int(k): v for k, v in d['ai'].items()}, ''))
        report(fights, us)
        raise SystemExit
    if sys.argv[1] == 'files':
        # saved real fights ({fight, logs}) in one or more directories; "us" = the name given last (default Brocanteur)
        dirs = [x for x in sys.argv[2:] if os.path.isdir(x)]; us = ([x for x in sys.argv[2:] if not os.path.isdir(x)] or ['Brocanteur'])[0]
        fights = []
        for D in dirs:
            for f in sorted(os.listdir(D)):
                d = json.load(open(os.path.join(D, f))); dd = (d.get('fight') or {}).get('data') or {}
                if dd.get('actions'):
                    fights.append((f[:-5], dd, {l['id']: l['name'] for l in dd['leeks'] if not l.get('summon')}, ''))
        report(fights, us)
        raise SystemExit
    from lw_api import LWSession
    rid = int(sys.argv[1]); lw = LWSession('main'); ME = lw.farmer['name']; fights = []
    for night in [int(x) for x in sys.argv[2:]]:
        D = S + 'r%dn%d/' % (rid - 6, night); os.makedirs(D, exist_ok=True)
        mf = json.load(open(S + 'myfights_%d_%d.json' % (rid, night)))
        res = collections.Counter(); ops = []; plans = []; cut = 0; errs = 0; nodmg = 0; nturn = 0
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
            s = json.dumps(d['logs']); res[h.get('result')] += 1
            cut += 'too_much_ops' in s; errs += s.count('V10 error')
            ops += [int(x) for x in re.findall(r'V10K T\d+ [^"]*?ops (\d+)', s)]
            plans += [int(x) for x in re.findall(r'V10 T\d+ V=[^"]*? plans=(\d+)', s)]
            nodmg += len(re.findall(r'V10A T\d+ no damage chosen', s)); nturn += len(re.findall(r'V10X T\d+', s))
            fights.append(('%d n%d' % (h['id'], night), dd, {l['id']: l['name'] for l in dd['leeks'] if not l.get('summon')},
                           'site result %s, fight winner %s' % (h.get('result'), ft.get('winner'))))
        ops.sort(); plans.sort()
        print('round %d night %d: %d saved fights, site results %s | cut %d, V10 errors %d | ops a turn median %.2fM max %.2fM | plans a turn median %d | turns %d, no damage chosen %d' % (
            rid, night, len(mf.get('fights', [])), dict(res), cut, errs, (ops[len(ops) // 2] if ops else 0) / 1e6, (ops[-1] if ops else 0) / 1e6,
            plans[len(plans) // 2] if plans else 0, nturn, nodmg))
    report(fights, ME)
