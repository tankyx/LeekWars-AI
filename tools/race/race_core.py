"""race_core.py: position value from a turn-by-turn race (docs/v11_race_eval_design.md, section 4).

Pure Python, only `math`: the same code is meant to move into V11 (60_search) once phase 0 validates it.

A side is a dict:
    life, max, tp, mp, str, mag, wis, res          current values (buffs already in the stats)
    rel  [[pct, left]]    relative shields         abs [[val, left]] absolute shields
    psn  [[tick, left]]   poisons queued on it      hot [[heal, left]] heals over time on it
    shk  [[tp, left]]     TP shackles on it
    cd   {item name: turns until ready}
    kit  [Item]           what it can use
    scale {'dir': f, 'psn': f, 'heal': f}   observed / prior output (section 5.2), 1.0 = kit prior
Item: dict name, cost, cd, uses (per turn, 0 = unlimited), minr, maxr, weapon, fx [(effect id, v1, v2, turns)].

race(A, B, turn, ...) -> info with the death plies of both sides (None = alive at the end of the window) and the
jet variance of the damage each side takes; prob(info, k) turns that into P(win) / P(draw) for A.
"""
import math

E_DMG, E_HEAL, E_REL, E_ABS, E_PSN, E_SHK_TP, E_ANTI = 1, 2, 5, 6, 13, 18, 23


def _copy(S):
    c = dict(S)
    for k in ('rel', 'abs', 'psn', 'hot', 'shk'):
        c[k] = [list(x) for x in S.get(k, ())]
    c['cd'] = dict(S.get('cd', {}))
    c['scale'] = dict(S.get('scale') or {})
    return c


def _mv(v1, v2, m):
    return (v1 + v2 / 2.0) * m, (v2 * m) ** 2 / 12.0


def prep(S):
    """Per-item numbers at the side's stats (constant through the race): [name, cost, cd, uses, minr, maxr, weapon,
    direct, direct var, [(poison tick, turns, var)], heal now, heal over time, hot turns, rel, abs, shield turns,
    TP shackle, antidote]."""
    ms = 1 + max(0, S['str']) / 100.0; mm = 1 + max(0, S['mag']) / 100.0
    mw = 1 + max(0, S['wis']) / 100.0; mr = 1 + max(0, S['res']) / 100.0
    out = []
    for it in S['kit']:
        d = dv = inst = hot = rel = ab = shk = 0.0; ht = 0; sl = 1; ps = []; anti = False
        for t, v1, v2, turns in it['fx']:
            if t == E_DMG:
                a, b = _mv(v1, v2, ms); d += a; dv += b
            elif t == E_PSN:
                a, b = _mv(v1, v2, mm); ps.append((a, max(1, turns), b))
            elif t == E_HEAL:
                a, _ = _mv(v1, v2, mw)
                if turns and turns > 0:
                    hot += a; ht = max(ht, turns)
                else:
                    inst += a
            elif t == E_REL:
                rel += _mv(v1, v2, mr)[0]; sl = max(sl, turns or 1)
            elif t == E_ABS:
                ab += _mv(v1, v2, mr)[0]; sl = max(sl, turns or 1)
            elif t == E_SHK_TP:
                shk += _mv(v1, v2, mm)[0]
            elif t == E_ANTI:
                anti = True
        out.append([it['name'], it['cost'], it['cd'], it['uses'], it['minr'], it['maxr'], it['weapon'],
                    d, dv, ps, inst, hot, ht, rel, ab, sl, shk, anti])
    S['_it'] = out
    att = [x for x in out if x[7] > 0 or x[9]]
    S['_reach'] = max([x[5] for x in att] or [0])
    S['_heals'] = sorted([x for x in out if (x[10] + x[11]) > 0 and not x[17]],
                         key=lambda x: -(x[10] + x[11] * x[12]) / max(1, x[1]))


def _usable(x, dist, mp):
    return dist is None or x[4] - mp <= dist <= x[5] + mp


def _landed(D, raw):
    rel = 0.0
    for r in D['rel']:
        rel += r[0]
    ab = 0.0
    for a in D['abs']:
        ab += a[0]
    return max(0.0, raw * (1 - min(100.0, rel) / 100.0) - ab)


def _dpt(X, D, dist):
    best = 0.0; sd = X['scale'].get('dir', 1.0); sp = X['scale'].get('psn', 1.0)
    for x in X['_it']:
        if (x[7] <= 0 and not x[9]) or X['cd'].get(x[0], 0) > 0 or not _usable(x, dist, X['mp']):
            continue
        v = _landed(D, x[7]) * sd + sum(a * n for a, n, _ in x[9]) * sp
        if v / max(1, x[1]) > best:
            best = v / max(1, x[1])
    return best


def act(X, D, geo, pol, acc):
    tp = X['tp']
    for s in X['shk']:
        tp -= s[0]
    tp = max(0, int(round(tp)))
    dist = geo[0]
    sd = X['scale'].get('dir', 1.0); sp = X['scale'].get('psn', 1.0); sh = X['scale'].get('heal', 1.0)
    # walk in: nothing reaches from here -> close by MP, down to our longest range
    if dist is not None and not any((x[7] > 0 or x[9]) and _usable(x, dist, X['mp']) for x in X['_it']):
        dist = geo[0] = max(X['_reach'], dist - X['mp'])
    q = 0.0
    for t, n in X['psn']:
        q += t * n
    if q > 0:
        for x in X['_it']:
            if x[17] and X['cd'].get(x[0], 0) <= 0 and x[1] <= tp:
                if q > x[1] * _dpt(X, D, dist):
                    X['psn'] = []; tp -= x[1]; X['cd'][x[0]] = x[2]
                    h = min(x[10], X['max'] - X['life']); X['life'] += h; acc['heal'] += h; acc['anti'] += 1
                break
    for x in X['_heals']:
        if X['cd'].get(x[0], 0) > 0 or x[1] > tp:
            continue
        if X['max'] - X['life'] > 0.5 * (x[10] + x[11] * x[12]) * sh:
            h = min(x[10] * sh, X['max'] - X['life']); X['life'] += h; acc['heal'] += h
            if x[11] > 0:
                X['hot'].append([x[11] * sh, x[12]])
            tp -= x[1]; X['cd'][x[0]] = x[2]
    if pol.get('shield'):
        for x in X['_it']:
            if (x[13] > 0 or x[14] > 0) and not x[6] and X['cd'].get(x[0], 0) <= 0 and x[1] <= tp:
                if x[13] > 0: X['rel'].append([x[13], x[15]])
                if x[14] > 0: X['abs'].append([x[14], x[15]])
                tp -= x[1]; X['cd'][x[0]] = x[2]
    their = _dpt(D, X, dist) if any(x[16] > 0 for x in X['_it']) else 0.0
    used = {}; held = X.get('held')
    while tp > 0:
        best = None; bv = 0.0; bc = 0
        for x in X['_it']:
            if (x[7] <= 0 and not x[9] and x[16] <= 0) or X['cd'].get(x[0], 0) > 0 or not _usable(x, dist, X['mp']):
                continue
            u = used.get(x[0], 0)
            if (x[3] and u >= x[3]) or (not x[6] and x[2] > 0 and u > 0):
                continue
            cost = x[1] + (1 if x[6] and held != x[0] else 0)
            if cost > tp:
                continue
            v = _landed(D, x[7]) * sd if x[7] > 0 else 0.0
            for a, k, _ in x[9]:
                v += a * k * sp
            v += x[16] * their * 0.5
            if v / cost > bv:
                best, bv, bc = x, v / cost, cost
        if best is None:
            break
        x = best; tp -= bc; used[x[0]] = used.get(x[0], 0) + 1
        if x[6]:
            held = x[0]
        elif x[2] > 0:
            X['cd'][x[0]] = x[2]
        if x[7] > 0:
            dl = _landed(D, x[7]) * sd
            D['life'] -= dl; acc['dir'] += dl; acc['var'] += x[8] * sd * sd
            ls = dl * max(0, X['wis']) / 1000.0
            if ls > 0:
                X['life'] = min(X['max'], X['life'] + ls); acc['heal'] += ls
        for a, k, pv in x[9]:
            D['psn'].append([a * sp, k]); acc['psn'] += a * k * sp; acc['var'] += pv * k * k * sp * sp
        if x[16] > 0:
            D['shk'].append([x[16], 1])
    X['held'] = held


def start_turn(X, acc):
    tick = 0.0
    for p in X['psn']:
        tick += p[0]
    if tick > 0:
        dmg = min(max(0.0, X['life']), tick)
        X['life'] -= tick; X['max'] -= dmg * 0.10; acc['psn_tick'] += tick
        for p in X['psn']:
            p[1] -= 1
        X['psn'] = [p for p in X['psn'] if p[1] > 0]
    if X['hot']:
        for h in X['hot']:
            X['life'] = min(X['max'], X['life'] + h[0]); h[1] -= 1
        X['hot'] = [h for h in X['hot'] if h[1] > 0]
    for k in ('rel', 'abs', 'shk'):
        if X[k]:
            for x in X[k]:
                x[1] -= 1
            X[k] = [x for x in X[k] if x[1] > 0]
    cd = X['cd']
    for n in cd:
        if cd[n] > 0:
            cd[n] -= 1


def race(A, B, turn, limit=64, dist=None, pol=None, max_plies=200):
    """A about to act at `turn`. Returns info: death plies (None = alive), the window, damage variance each takes."""
    pol = pol or {}
    A = _copy(A); B = _copy(B)
    prep(A); prep(B)
    acc = ({'dir': 0.0, 'psn': 0.0, 'heal': 0.0, 'var': 0.0, 'anti': 0, 'psn_tick': 0.0},
           {'dir': 0.0, 'psn': 0.0, 'heal': 0.0, 'var': 0.0, 'anti': 0, 'psn_tick': 0.0})
    death = [None, None]
    geo = [dist]
    side = (A, B)
    for ply in range(max_plies):
        i = ply % 2
        X = side[i]; D = side[1 - i]
        start_turn(X, acc[i])
        if X['life'] <= 0:
            death[i] = ply; break
        act(X, D, geo, pol, acc[i])
        if D['life'] <= 0:
            death[1 - i] = ply; break
    return {'ta': death[0], 'tb': death[1], 'L': 2 * (limit - turn) + 1, 'var_a': acc[1]['var'], 'var_b': acc[0]['var'],
            'dealt_a': acc[0]['dir'] + acc[0]['psn'], 'dealt_b': acc[1]['dir'] + acc[1]['psn'],
            'acc_a': acc[0], 'acc_b': acc[1], 'plies': ply + 1}


def _phi(x):
    return 0.5 * (1 + math.erf(x / 1.4142135623730951))


def prob(info, k):
    """P(win), P(draw) for A. Death times ~ normal around the simulated ply, sd (plies) = 2 x (jet sd in turns +
    k x sqrt(turns to that death)); k is the one spread parameter (fitted once, checked for transfer)."""
    L = float(info['L'])
    ta, tb = info['ta'], info['tb']
    if ta is None and tb is None:
        return 0.0, 1.0

    def sd(t, var, dealt):
        turns = max(1.0, t / 2.0)
        rate = max(1.0, dealt / turns)
        return 2.0 * (math.sqrt(var) / rate + k * math.sqrt(turns)) + 0.3
    if tb is None:
        sa = sd(ta, info['var_a'], info['dealt_b'])
        # B's death unknown (beyond the window): A survives the window or not
        return 0.0, 1 - _phi((L - ta) / sa)
    sb = sd(tb, info['var_b'], info['dealt_a'])
    if ta is None:
        pb = _phi((L - tb) / sb)
        # B dies in the window with pb; and with the spread, A could have died first: mirror the margin
        sa = sb
        ta_eff = tb + max(4.0, info['plies'] - tb)        # A at least past the end of the simulated race
        pw = pb * _phi((ta_eff - tb) / math.hypot(sa, sb))
        return pw, 1 - pb
    sa = sd(ta, info['var_a'], info['dealt_b'])
    s = math.hypot(sa, sb)
    p_first = _phi((ta - tb) / s)                          # B dies before A
    pd = (1 - _phi((L - ta) / sa)) * (1 - _phi((L - tb) / sb))
    pw = max(0.0, p_first * _phi((L - tb) / sb))
    return min(1.0, pw), min(1.0 - pw, pd)


def expected(info, k):
    pw, pd = prob(info, k)
    return pw + 0.5 * pd
