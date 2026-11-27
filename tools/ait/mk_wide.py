"""mk_wide.py <out file> [NAME=value ...]: the tournament build (V10/ab/ait_r2a.py) + the wide search.

Spare operations go to (1) every reachable end cell for the best plans (WIDE_ENDS), (2) a full search on other enemy leeks
we can attack this turn (MULTI_TARGET), (3) more enemy summons as targets. Switches (defaults = all on):
  WARM_FRAC=0.85 WIDE_ENDS=True WIDE_PLANS=3 MULTI_TARGET=2 MT_MIN_GAIN=0.02 MT_COST=600000 MAX_BULB_TARGETS=6
With WARM_FRAC=0.5 WIDE_ENDS=False MULTI_TARGET=0 MAX_BULB_TARGETS=3 the file must play exactly like ait_r2a."""
import os
import sys, ast
import os
src = open(os.environ.get('WIDE_BASE', 'V10/ab/ait_r2a.py')).read()
sw = dict(WARM_FRAC='0.85', WIDE_ENDS='True', WIDE_PLANS='3', MULTI_TARGET='2', MT_MIN_GAIN='0.02', MT_COST='600000', MAX_BULB_TARGETS='6')
for a in sys.argv[2:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:70])
    src = src.replace(a, b)


# --- budget: the search may use more of the turn (what runs after it costs under 25k operations on the server)
rep("WARM_FRAC = 0.50\n", "WARM_FRAC = %s\n" % sw['WARM_FRAC'])
rep('def over(frac=1.0):\n    """True once the search should stop (ops past frac x OPS_STOP)."""\n    return ops() > OPS_STOP * frac\n',
    'OPS_BASE = [0]          # multi-target: operations already used when a further search starts (its shares count from there)\n\n\n'
    'def over(frac=1.0):\n    """True once the search should stop (ops past frac x OPS_STOP)."""\n    return ops() > OPS_BASE[0] + (OPS_STOP - OPS_BASE[0]) * frac\n')
rep("    return System.operations > OPS_STOP * frac or (_CLK[1]", "    return System.operations > OPS_BASE[0] + (OPS_STOP - OPS_BASE[0]) * frac or (_CLK[1]")
rep("MAX_BULB_TARGETS = 3\n", "MAX_BULB_TARGETS = %s\n" % sw['MAX_BULB_TARGETS'])
rep("        self.n_atk = 0                    # attacking plans evaluated\n",
    "        self.n_atk = 0                    # attacking plans evaluated\n"
    "        self.best_idle = -9.0             # best value among the evaluated plans that deal nothing (multi-target baseline)\n"
    "        self.n_wide = 0                   # end cells scored by the wide pass\n")
# --- the leaf loop, refactored: one scoring function for the normal and the wide pass
a0 = "    for _, _, gi, plan, r in order:\n        if (over() and (not CPU_STOP or evaluated >= 2)) or (REPLY_CUT and cx.cut):\n"
a1 = "    return best, evaluated\n\n\n"
i0 = src.index(a0); i1 = src.index(a1)
assert src.count(a0) == 1 and src.count(a1) == 1
new = '''    acc = [best, evaluated]
    tops = []                  # WIDE_ENDS: (best value on the normal end cells, order index, plan record)

    def score_end(e, plan, r, sigb, is_setup, prep, lasting, healable, self_lost):
        """Value of `plan` ending on cell e (None: not a legal / allowed end); books the result in acc / cx."""
        A1, B1, c1, dealt, sim = r
        de = dist(e, ecell)
        if is_setup and de > setup_reach:
            return None            # a setup turn must leave the detonation reachable next turn
        if prep and de > a_reach:
            return None            # a prep buff with no strike next turn is wasted
        if e != c1:
            if c1 == cell0:
                pl = reach.get(e)
            elif dist(c1, e) > sim['mp']:
                return None
            else:
                pl = path_len(c1, e)
            if pl is None or pl < 0 or pl > sim['mp']:
                return None
        if B1['life'] <= 0:
            v = 1.1
        else:
            if sigb[0] is None:
                sigb[0] = (state_sig(A1), state_sig(B1), B1['cell'], bool(B1.get('unheal')), bool(B1.get('amputated')),
                           A1.get('used') if READY_ON else None)
            v = leaf(cx, A1, B1, e, t, sigb[0])
            if REPLY_CUT and cx.cut:
                return 'cut'           # their options were cut by the budget: this leaf saw no reply
        # certain damage now is worth more than the model's uncertain future; lasting damage
        # counts too (queued poison at half - REMOVED poison (superinfection, liberation) is
        # lost future damage, so no clip at 0 -, max HP burned by nova / erosion in full);
        # direct damage their ready heals can undo next turn counts less
        v += k_aggr * (dealt - HEALABLE_W * healable + lasting) / b_max
        # our own HP lost during our turn (damage return - e.g. a bramble at ~260% -, self-harm)
        # weighs like the damage we deal: attacking into a reflect is not "free"
        if self_lost > 0:
            v -= k_aggr * self_lost / a_max
        # anti-stall: ending far outside our attack range costs a little, more as the fight drags
        if de > maxr:
            v -= stall * (de - maxr) * ramp
        # edge discipline: dealing nothing this turn, never end inside their next-turn reach
        if EDGE and dealt <= 0 and de <= b_reach:
            v -= EDGE_W
        # standoff (nobody lost HP for 2+ turns): hiding without dealing damage costs more
        if IDLE[0] >= 2 and dealt <= 0 and not geo(e, ecell)[1]:
            v -= STANDOFF_W * pr
        # engagement drive: a standoff that lasts (3+ idle turns) while we are
        # out of range is broken by closing in, more strongly as the fight drags on
        if IDLE[0] >= (3 if AGGRO <= 1.0 else 1) and d_now > maxr:
            v += ENGAGE_W * pr * AGGRO * (d_now - de)
        acc[1] += 1
        if dealt > 0:
            cx.n_atk += 1
            if v > cx.best_atk[0]:
                cx.best_atk = (v, dealt, ' '.join((s[0] == 'move' and 'M%d' % s[1]) or s[1].name[:6] for s in plan) + (' M%d' % e if e != c1 else ''))
        elif v > cx.best_idle:
            cx.best_idle = v
        if v > acc[0][0]:
            acc[0] = (v, plan + ([('move', e)] if e != c1 else []),
                      (dealt, Field.cellDistance(e, ecell), bool(Field.lineOfSight(e, ecell)), cx.last_reply))
        return v

    for oi, (_, _, gi, plan, r) in enumerate(order):
        if (over() and (not CPU_STOP or acc[1] >= 2)) or (REPLY_CUT and cx.cut):
            break                  # CPU_STOP: a stall before this loop must not leave the turn with no scored plan
        A1, B1, c1, dealt, sim = r
        is_setup = groups[gi] == 'nuke_setup'
        # buff sync: a plan that deals nothing may only carry damage buffs that last into next turn (prep),
        # and must end within our strike reach (the nuke combo keeps the owner's own rules)
        prep = False
        if BUFF_SYNC and dealt <= 0 and groups[gi] not in ('nuke', 'nuke_setup'):
            db = [s_[1] for s_ in plan if s_[0] == 'use' and sync_buff(s_[1])]
            if db:
                if min(buff_turns(it) for it in db) < 2:
                    continue
                prep = True
        sigb = [None]              # memo key part shared by the plan's end cells, built at the first leaf
        # plan-level terms: the same for every end cell of this plan
        lasting = 0.5 * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])
        healable = 0.0 if B1.get('unheal') else min(dealt, cx.b_heal_next)
        self_lost = max(0.0, A['life'] - A1['life'])
        n_end = 0; pbest = None
        ends = end_cells(cx, c1, reach, ecell)
        if END_LOCAL and sim['mp'] > 0:
            ends = ends + [c for c in local_ends(cx, c1, sim['mp'], ecell) if c not in ends]
        for e in ends:
            n_end += 1
            if n_end & CHK_E == 0 and over():      # the budget check is an engine call: every 4th cell
                break
            v = score_end(e, plan, r, sigb, is_setup, prep, lasting, healable, self_lost)
            if v is None:
                continue
            if v == 'cut':
                break
            if pbest is None or v > pbest:
                pbest = v
        if WIDE_ENDS and pbest is not None and B1['life'] > 0 and sim['mp'] > 0:
            tops.append((pbest, oi, plan, r, sigb, is_setup, prep, lasting, healable, self_lost, ends))
    if WIDE_ENDS and tops and not over(0.9):
        # spare operations: every other reachable cell as the end of the best plans (hidden from the target first,
        # then nearest to it). The reply on a cell is cached per cell, so the 2nd and 3rd plan cost little.
        tops.sort(key=lambda x: (-x[0], x[1]))
        allc = sorted(reach, key=lambda c: (geo(c, ecell)[1], dist(c, ecell), c))
        for pb, oi, plan, r, sigb, is_setup, prep, lasting, healable, self_lost, ends in tops[:WIDE_PLANS]:
            stop = False
            for e in allc:
                if e in ends:
                    continue
                if over():
                    stop = True
                    break
                v = score_end(e, plan, r, sigb, is_setup, prep, lasting, healable, self_lost)
                if v == 'cut':
                    stop = True
                    break
                if v is not None:
                    cx.n_wide += 1
            if stop:
                break
    return acc[0], acc[1]


'''
src = src[:i0] + new + src[i1 + len("    return best, evaluated\n\n\n"):]
rep("MAX_BULB_CELLS = 8\n",
    "MAX_BULB_CELLS = 8\nWIDE_ENDS = %s        # with operations left after the normal pass: every reachable end cell for the best plans\n"
    "WIDE_PLANS = %s\nMULTI_TARGET = %s       # other enemy leeks searched in full when we can attack them this turn (0 = off)\n"
    "MT_MIN_GAIN = %s     # an alternate target must beat the focus plan's gain over doing nothing by this much\n"
    "MT_COST = %s        # operations a further full search needs before it is started\n"
    % (sw['WIDE_ENDS'], sw['WIDE_PLANS'], sw['MULTI_TARGET'], sw['MT_MIN_GAIN'], sw['MT_COST']))
# --- multi-target: after the focus search, the same search on other enemy leeks we can attack
rep("LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)\n",
    '''def multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n):
    """With operations left after the focus search: the same search on the other enemy leeks we can attack this turn
    (nearest first). A target replaces the focus when its best plan deals damage and gains more over that target's
    best do-nothing plan than the focus plan does over its own. Returns (best, n, enemy entity, B, others, note)."""
    global LAST_CX
    cx0 = LAST_CX
    try:
        return _multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n)
    except Exception as ex:
        OPS_BASE[0] = 0
        LAST_CX = cx0
        for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
            c.clear()
        log('V10 multi error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return best, n, enemy, B, others, ''


def _multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n):
    global LAST_CX
    cx0 = LAST_CX
    if cx0 is None or best[1] is None or ops() + MT_COST > OPS_STOP:
        return best, n, enemy, B, others, ''
    g0 = (best[0] - cx0.best_idle) if (best[2] and best[2][0] > 0 and cx0.best_idle > -9.0) else 0.0
    offensive = [it for it in A['items'] if it.offensive and not it.special and it.current_cooldown() == 0 and not it.is_si]
    if not offensive:
        return best, n, enemy, B, others, ''
    maxr = max(it.maxr for it in offensive)
    reach = reachable(A['cell'], m.mp)
    cands = []
    for O in others:
        oc = O['cell']; d = dist(A['cell'], oc)
        if d > m.mp + maxr or O.get('invincible'):
            continue
        for c in reach:
            if dist(c, oc) <= maxr and usable_from(c, oc, offensive):
                cands.append((d, O['id'], O))
                break
    if not cands:
        return best, n, enemy, B, others, ''
    cands.sort(key=lambda x: (x[0], x[1]))
    ents = {x.id: x for x in theirs}
    chosen = (g0, best, n, enemy, B, others, cx0); tried = 0
    for d, oid, O in cands[:MULTI_TARGET]:
        if ops() + MT_COST > OPS_STOP or oid not in ents:
            break
        for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
            c.clear()
        oth = [B] + [X for X in others if X['id'] != oid]
        OPS_BASE[0] = ops()
        try:
            b2, n2 = choose_plan(A, O, A['cell'], m.tp, m.mp, wid, A['items'], bulbs, oth)
        finally:
            OPS_BASE[0] = 0
        cx2 = LAST_CX; tried += 1; n += n2
        if b2[1] is None or not b2[2] or b2[2][0] <= 0 or cx2 is None or cx2.best_idle <= -9.0:
            continue
        g = b2[0] - cx2.best_idle
        if g > chosen[0] + MT_MIN_GAIN:
            chosen = (g, b2, n, ents[oid], O, oth, cx2)
    for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
        c.clear()
    LAST_CX = chosen[6]
    note = 'mt %d/%d' % (tried, len(cands))
    if chosen[3] is not enemy:
        note += ' -> %s gain %.3f vs %.3f' % (chosen[3].name, chosen[0], g0)
    return chosen[1], n, chosen[3], chosen[4], chosen[5], note


LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)
''')
rep("        best, n = choose_plan(A, B, A['cell'], m.tp, m.mp, w.id if w is not None else -1, A['items'], bulbs, others)\n        v, plan, info = best\n",
    "        best, n = choose_plan(A, B, A['cell'], m.tp, m.mp, w.id if w is not None else -1, A['items'], bulbs, others)\n"
    "        mt_note = ''\n"
    "        if MULTI_TARGET and others and not boss:\n"
    "            best, n, enemy, B, others, mt_note = multi_target(A, B, enemy, theirs, others, bulbs, m, w.id if w is not None else -1, best, n)\n"
    "        v, plan, info = best\n")
rep("        k_search = cpu_ms()\n        cxl = LAST_CX\n",
    "        k_search = cpu_ms()\n        cxl = LAST_CX\n"
    "        if cxl is not None and (cxl.n_wide or mt_note):\n"
    "            log('V10W T%d stop %d wide %d %s' % (Fight.turn, OPS_STOP, cxl.n_wide, mt_note))\n")
ast.parse(src)
open(sys.argv[1], 'w').write(src)
print('wrote', sys.argv[1], len(src), sw)
