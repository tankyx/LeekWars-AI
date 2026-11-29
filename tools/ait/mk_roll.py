"""mk_roll.py <base (V10 ait lineage)> <out> [NAME=value ...]: a cooldown-aware exchange rollout in the leaf.

Round 6 official night (r6k, 43rd of 131, 11-29): the top-60 AIs got 9.3 damage per attack TP to our 5.7-6.2. They
fired 71% of their attack TP under protein (us 50%), almost never into our helmet unbuffed (117 attacks vs our ~400 at
~1 damage / TP), kept a helmet up when we could hit, and healed 3x more than us in the 54 losses vs ranks 31-60.
The value net (trained at level 300) is blind to that cycle; the race leaf (mk_race.py) saw life but not shields,
buff timers or cooldowns.
ROLL_W   below ROLL_LVL the leaf = (1 - ROLL_W) x leaf + ROLL_W x roll. roll plays ROLL_H more turns for each side
         from the leaf state (us first, the start of our next turn) with a kit-agnostic playout policy built from the
         items' effects: heal when the missing life covers ROLL_HEAL of the heal, shield when the other side can hit
         us next, damage buff when we can hit now, then attacks by expected damage per TP AFTER the target's shields
         (per hit: abs off every hit). Cooldowns from the engine + what our plan / their reply used; shields / buffs
         cast this turn or in the reply last their remaining turns. Distance closes by each side's MP until in range.
         Value = 1 / 0 on a kill, else sigmoid(ROLL_K x (our life share - theirs)). The enemy's live MP (0 when the
         passive detector parked it); off after FIRE_IDLE turns without damage (else a stand-off: r6o sat at
         distance 23 for 46 turns vs the idle bot).
Off (ROLL_W=0) = the base file."""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(ROLL_W='0.5', ROLL_H='3', ROLL_K='4.0', ROLL_LVL='200', ROLL_HEAL='0.6', ROLL_Q='1')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("""def _leaf(cx, A1, B1, our_cell, turn, real=None):
""", """ROLL_W = %(ROLL_W)s       # leaf weight of the exchange rollout below ROLL_LVL (the net was trained at level 300)
ROLL_H = %(ROLL_H)s         # turns played for each side
ROLL_K = %(ROLL_K)s
ROLL_LVL = %(ROLL_LVL)s
ROLL_HEAL = %(ROLL_HEAL)s     # heal when the missing life is at least this share of the heal
ROLL_Q = %(ROLL_Q)s          # memo grain on life (HP) and distance: coarser = fewer playouts (they cost plans)
_ROLL = {}         # rollout memo; cleared every turn with the leaves
_RKIT = {}         # id(item list) -> playout kit


def roll_kit(S):
    \"\"\"(heals, shields, buffs, attacks) of a side's items for the playout: heals (it, amount), shields (it, abs, rel,
    turns), buffs (it, raw STR, STR buff, turns), attacks (it, per-hit values, max uses, max range).\"\"\"
    k = id(S['items'])
    r = _RKIT.get(k)
    if r is not None:
        return r
    he, sh, bu, at = [], [], [], []
    for it in S['items']:
        if it.cost <= 0:
            continue
        hits = [x[1] for x in it.fx_leek if x[0] == E_DAMAGE and not x[4]]
        if hits and it.offensive:
            at.append((it, hits, it.max_uses if it.weapon or it.cooldown <= 0 else 1, it.maxr))
            continue
        if not it.self_cast:
            continue
        fs = it.fx_self
        h = sum(x[1] for x in fs if x[0] in (E_HEAL, E_RAW_HEAL))
        ab = sum(x[1] for x in fs if x[0] in (E_ABS_SHIELD, E_RAW_ABS))
        rl = sum(x[1] for x in fs if x[0] in (E_REL_SHIELD, E_RAW_REL))
        rs = sum(x[1] for x in fs if x[0] == E_RAW_STR)
        bs = sum(x[1] for x in fs if x[0] == E_BUFF_STR)
        tn = max([x[2] for x in fs] + [1])
        if h > 0:
            he.append((it, h))
        if ab > 0 or rl > 0:
            sh.append((it, ab, rl, tn))
        if rs > 0 or bs > 0:
            bu.append((it, rs, bs, tn))
    r = _RKIT[k] = (he, sh, bu, at)
    return r


def _roll_turn(me_, op, kit, d):
    \"\"\"One playout turn of side me_ on side op (dicts of the playout state); returns the new distance.\"\"\"
    he, sh, bu, at = kit
    cd = me_['cd']
    for i in list(cd):
        if cd[i] > 0:
            cd[i] -= 1
    # effects run down at their holder's turn start (engine: a helmet cast on turn n goes at the start of n + 2)
    me_['str_t'] = max(0, me_['str_t'] - 1)
    if me_['str_t'] <= 0:
        me_['str_x'] = 0.0
    me_['sh_t'] = max(0, me_['sh_t'] - 1)
    if me_['sh_t'] <= 0:
        me_['abs'] = 0.0; me_['rel'] = 0.0
    tp = me_['tp']
    mr = me_['maxr']
    if d > mr:
        d = max(mr, d - me_['mp'])
    can_hit = d <= mr
    # heal
    for it, h in he:
        if cd.get(it.id, 0) > 0 or it.cost > tp:
            continue
        amt = h * (1 + max(0, me_['wis']) / 100.0)
        miss = me_['max'] - me_['life']
        if miss >= ROLL_HEAL * amt:
            me_['life'] += min(amt, miss); tp -= it.cost; cd[it.id] = it.cooldown
    # shield when they can hit us on their turn
    if d <= op['maxr'] + op['mp']:
        for it, ab, rl, tn in sh:
            if cd.get(it.id, 0) > 0 or it.cost > tp:
                continue
            f = 1 + max(0, me_['res']) / 100.0
            me_['abs'] = max(me_['abs'], ab * f); me_['rel'] = max(me_['rel'], rl * f); me_['sh_t'] = tn
            tp -= it.cost; cd[it.id] = it.cooldown
    if not can_hit:
        me_['tp_left'] = tp
        return d
    for it, rs, bs, tn in bu:
        if cd.get(it.id, 0) > 0 or it.cost + 2 > tp:
            continue
        me_['str_x'] = max(me_['str_x'], rs + bs * (1 + max(0, me_['sci']) / 100.0)); me_['str_t'] = tn
        tp -= it.cost; cd[it.id] = it.cooldown
    # attacks: best expected damage per TP after the target's shields, until no TP
    mult = 1 + max(0, me_['str'] + me_['str_x']) / 100.0
    uses = {}
    while tp > 0 and op['life'] > 0:
        best = None
        for it, hits, mu, rmax in at:
            if rmax < d or it.minr > d or it.cost > tp or uses.get(it.id, 0) >= mu or cd.get(it.id, 0) > 0:
                continue
            dm = 0.0
            for v in hits:
                x = v * mult
                dm += max(0.0, x - x * op['rel'] / 100.0 - op['abs'])
            if dm <= 0:
                continue
            if best is None or dm / it.cost > best[0]:
                best = (dm / it.cost, it, dm)
        if best is None:
            break
        _, it, dm = best
        op['life'] -= dm; tp -= it.cost; uses[it.id] = uses.get(it.id, 0) + 1
        if not it.weapon and it.cooldown > 0:
            cd[it.id] = it.cooldown
    me_['tp_left'] = tp
    return d


def _roll_side(S, used, role):
    \"\"\"Playout state of a side at the start of its next own turn of the rollout.\"\"\"
    kit = roll_kit(S)
    cd = {}
    for it in S['items']:
        if it.weapon:
            continue
        # _roll_turn takes one off as the side's turn starts; usable when that leaves 0. Used now (our plan / their
        # reply): its base cooldown; else ours runs one turn, theirs two (their reply turn, then this one)
        if it.id in used:
            cd[it.id] = max(0, it.cooldown)
        else:
            cd[it.id] = max(0, it.current_cooldown() - (0 if role == 'me' else 1))
    he, sh, bu, at = kit
    sh_used = any(x[0].id in used for x in sh)
    bu_used = any(x[0].id in used for x in bu)
    stx = max(0.0, (S['cur'].get('strength') or 0) - S['strength'])
    tn_s = max([x[3] for x in sh] + [1]); tn_b = max([x[3] for x in bu] + [1])
    # live MP: 0 for an enemy the passive detector parked (it never walks in: the playout must not wait for it)
    return {'life': max(0.0, S['life']), 'max': max(1.0, S['max']), 'tp': max(1, int(S['tp'])),
            'mp': max(0, int(S.get('mp_live', S['mp']))),
            'str': S['strength'], 'wis': S['wisdom'], 'res': S['resistance'], 'sci': S['science'],
            'abs': S['abs'], 'rel': S['rel'], 'str_x': stx,
            # turns left, taken off at the holder's next turn start: cast now (our plan / their reply) = its duration,
            # an older one is on its last turn
            'sh_t': tn_s if sh_used else (1 if S['abs'] > 0 or S['rel'] > 0 else 0),
            'str_t': (tn_b if bu_used else 1) if stx > 0 else 0,
            'cd': cd, 'maxr': max([x[3] for x in at] + [0])}


def roll(a, b, d0, used_a, used_b):
    \"\"\"P(we win) after ROLL_H playout turns each, from the start of our next turn.\"\"\"
    q = ROLL_Q
    key = (int(a['life'] // q), int(b['life'] // q), int(a['abs']), int(b['abs']), int(a['cur'].get('strength') or 0) // 10,
           int(b['cur'].get('strength') or 0) // 10, min(int(d0), 24) // (2 if q > 1 else 1), used_a, used_b)
    v = _ROLL.get(key)
    if v is not None:
        return v
    A = _roll_side(a, used_a, 'me'); B = _roll_side(b, used_b, 'op')
    ka = roll_kit(a); kb = roll_kit(b)
    d = d0
    v = None
    for _ in range(ROLL_H):
        d = _roll_turn(A, B, ka, d)
        if B['life'] <= 0:
            v = 1.0; break
        d = _roll_turn(B, A, kb, d)
        if A['life'] <= 0:
            v = 0.0; break
    if v is None:
        z = ROLL_K * (A['life'] / A['max'] - B['life'] / B['max'])
        v = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
    _ROLL[key] = v
    return v


def _leaf(cx, A1, B1, our_cell, turn, real=None):
""" % sw)
rep("""    if FFA_N[0] > 1:
        return FFA_W[0] * (w * v_f + (1.0 - w) * v_no) + (1.0 - FFA_W[0]) * ffa_self(a, b, turn, d0, los0, ('o', d0, los0))
    return w * v_f + (1.0 - w) * v_no
""", """    if FFA_N[0] > 1:
        return FFA_W[0] * (w * v_f + (1.0 - w) * v_no) + (1.0 - FFA_W[0]) * ffa_self(a, b, turn, d0, los0, ('o', d0, los0))
    v = w * v_f + (1.0 - w) * v_no
    if ROLL_W and (a.get('level') or 0) < ROLL_LVL and IDLE[0] < FIRE_IDLE:
        # off after FIRE_IDLE turns without damage: the playout has both sides walk in, so a stand-off looks
        # right to it (whoever enters range first is hit first); the draw breakers take over
        v = (1.0 - ROLL_W) * v + ROLL_W * roll(a, b, d0, A1.get('used', frozenset()), b.get('used', frozenset()))
    return v
""")
# the rollout memo is cleared with the leaves
n = src.count("(_PACKS, _SPL, _LEAVES, _NETS, _RK)")
rep("(_PACKS, _SPL, _LEAVES, _NETS, _RK)", "(_PACKS, _SPL, _LEAVES, _NETS, _RK, _ROLL)", n)
rep("(_ctx_cache, _GEO, _GEO_E, _PL, _SPL, _PACKS, _LEAVES, _NETS, _RK)", "(_ctx_cache, _GEO, _GEO_E, _PL, _SPL, _PACKS, _LEAVES, _NETS, _RK, _ROLL, _RKIT)")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
