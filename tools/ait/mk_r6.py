"""mk_r6.py <base (r5g2 lineage)> <out> [NAME=value ...]: round 6 (1 v 1, level 10) - break standoffs with static enemies.

Round 6 warm-ups 1+2 (100 fights, r5g2): 52 W / 16 D / 32 L. 13 of the 16 draws had 0 damage on both sides over 64 turns;
in those the enemy moved 0-5 times in the whole fight (6 never cast anything: dead AIs). Our leek walked 2-3 turns,
then parked 14-22 cells away with its 4 MP unused for 60 turns. Server repro vs a do-nothing AI (v10_chk_idle): 1 draw
in 2. Cause: the reply model always lets the enemy walk its full MP and shoot, so every cell nearer than its MP + range
reads as a hit taken, and the anti-stall / engagement terms are too small to beat that.
PASSIVE    1 v 1 only: once the enemy has stood on the same cell for PASSIVE_N of our turns in a row while nobody lost
           HP, plan as if it has 0 MP (its reply only hits from where it stands). We walk to the edge of its weapon range
           (LoS and paths are still modelled) and strike first; a camper that fires when we arrive is a fair exchange
           with the first shot ours. The first time anyone loses HP or it moves, normal modelling resumes.
REPLY_BUFF the enemy reply may open with a ready self-cast damage buff (protein: raw +80-100 STR for 2 turns, = +80%
           damage at STR 12) when TP is left to attack after it; the variant worse for us counts. 32 losses of the
           warm-ups: e.g. 55036138 T4 we predicted a reply of 84 and ended 5 cells away, they cast protein + machine
           gun x2 = 168 (we died next turn). enemy_options never lists self buffs, so the reply skipped them.
SHIELD_HOLD a plan that casts a shield chip (helmet: 3-turn cooldown) on a cell where the predicted reply is 0 loses
           SHIELD_HOLD_W: warm-ups 1+2 cast helmet on 162 no-attack turns with a reply of 0 (approach, no LoS) and
           then met the enemy's protein + machine gun burst (~150) with helmet on cooldown: 25 attack turns with a
           predicted reply >= 100 and no helmet, the turns we died on. Helmet absorbs ~16 a hit = ~100 of a MG burst.
           REJECTED (r6d, 0.1): helmet casts 0.97 -> 0.22 a fight, exposed turns (reply >= 100, no helmet) 0.50 -> 0.56,
           died 0.50 vs 0.47, 15-16-1 vs r5g2 over 32 server fights. Default off.
END_CAP    turns with System.maxOperations <= END_CAP_OPS (level-10 leeks: 1 core = ~1M): each plan is scored on its
           firing cell + up to END_CAP_LOC hidden cells near it + END_CAP_REST approach cells instead of ~26 cells.
           Warm-ups: 312 of 428 combat turns ran into the 850k stop with only 26-40 (plan, end cell) pairs scored -
           the first plan or two (no prefix, most damage); helmet + attack plans were never scored.
           REJECTED (r6e): vs r6b 8-18-6 over 32 server fights, died 0.56 vs 0.25 - the dropped end cells (retreats /
           approaches) matter more than the extra plans. Default off.
BFS        same small-budget turns, all end cells kept but scored breadth-first: every plan on its firing cell + its
           BFS_K nearest hidden cells first, then the remaining end cells plan by plan while the budget lasts.
           REJECTED (r6f): vs r6b 11-15-6 over 32 server fights, died 0.47 vs 0.34. Default off.
EXCH_W     the predicted reply (HP the enemy takes off us next turn) costs k_aggr x EXCH_W / our max life, mirroring the
           damage-now term. Diagnostic build (tools/ait/mk_pdiag.py, rigs pd1/pd2): the value net trained on level-300
           ladder fights barely sees life at level 10 (fight 55042875 T5: reply 158 vs 58 on 207 HP = leaf 0.446 vs
           0.523), while k_aggr reaches ~1.7 at the first exchange (pressure +0.5 per idle approach turn, BUFF_COMMIT):
           pebble + MG x2 (77 dealt, 158 taken) 1.074 beat helmet + pebble + MG (49 dealt, 58 taken) 1.022.
           r6g (EXCH 1.0): vs r6b 30-16-18 / 64, died 0.25 vs 0.47; vs r5g2 20-8-4 / 32; but vs the do-nothing AI 5/8
           (3 draws: the reply cost kept it out of the passive enemy's range) -> off while PASSIVE is active (r6h):
           REJECTED, r6h vs r6g 7-14-11 / 32 and still 2 idle draws in 8 (EXCH_PASS_OFF, default off).
PASS_PULL  the idle draws left are detours: 16 cells away in a straight line, 20 to walk around obstacles; the engagement /
           anti-stall terms use straight-line distance, so no cell of the detour scores better. While PASSIVE is active:
           walking distance from the enemy (BFS once a turn) pulls, + PASS_PULL x pressure per step closer.
           r6i: vs the do-nothing AI 15/16, vs r6g 17-14-1, but vs r5g2 33-30-1 / 64 (r6g 32-20-12): the pull walks
           into campers that fight back (r5g2 buffs every 3 turns and shoots when we arrive).
INERT_N    the pull only once the enemy has carried no effect at all (no buff / shield of its own) for INERT_N of our
           turns in a row: a dead AI never casts, a camper keeps protein / helmet up (r6j).
           r6j (defaults): vs the do-nothing AI 15/16; vs r5g2 39-14-11 / 64 (score 0.70), died 0.22 vs 0.61, exposed
           turns (reply >= 100, no helmet) 0.11 vs 0.44; vs r6g 8-8-16 / 32; 0 errors / cuts.
Results (server rigs, round 6 template, data/ait/srv_r6/): r6a (PASSIVE) vs a do-nothing AI 8/8 (r5g2 5/8), vs r5g2
12-13-7 / 32; r6b (PASSIVE + REPLY_BUFF) vs the do-nothing AI 8/8, vs r5g2 28-29-7 / 64, reply bias +1.2 (r5g2 +2.7)
HP a turn; 0 errors / cuts.
FIRE_PULL  warm-up 3 (r5g2, data/ait/r6n3): 14 of 17 draws 0-0, half of them 3-5 cells apart with no line of sight
           ("attacking plans evaluated=0" every turn): the engagement drive needs d > max range, PASS_PULL needs an inert
           enemy, and these drawers keep helmet / protein up. While PASSIVE is active, or after FIRE_IDLE idle turns:
           walking distance to the nearest firing cell (range 1..our max range, LoS onto the enemy's cell; BFS once a
           turn) pulls on plans that deal nothing, + FIRE_PULL x pressure per step, down to 1 step away (the last step
           is taken by an attacking plan or the reply model refuses it).
           r6k (FIRE_SAFE off): vs the camper bot (V10/ab/ait_camp.py: helmet + protein, parks, never shoots) 16/16
           (r6j 12-4 draws); vs r5g2 42-5-17 / 64 (r6j 39-11-14); vs r6j 26-5-33 / 64 - pulled in before contact
           12-19-1 vs r6j (it shoots first from its camp), 11-4-1 vs r5g2.
FIRE_SAFE  the pull stops our MP short of the firing cells (one walk + shot away) until the enemy is shown harmless:
           inert (INERT_N), or it passed a shot (our plan's predicted reply >= 5 and we lost no HP) and never hit us,
           or FIRE_LATE idle turns. FIRE_FULLMP: the reply is also planned with its full MP until then.
           r6l (FIRE_SAFE): vs r6j 23-4-37 / 64, vs r5g2 18-1-13 / 32 - REJECTED. r6m (+ FIRE_FULLMP): vs r6j 32-10-22,
           vs r5g2 34-1-29 / 64 (died 0.45; r6k 0.27) - REJECTED (wins the mirror, loses the field proxy). Default off:
           the defaults build r6k (vs the do-nothing AI 16/16, camper bot 16/16, r5g2 0.70, r6j 0.445; 0 errors / cuts).
Off = the base file. Switches: PASSIVE=True PASSIVE_N=3 REPLY_BUFF=True SHIELD_HOLD=False SHIELD_HOLD_W=0.1"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(FIRE_PULL='0.03', FIRE_IDLE='8', FIRE_SAFE='False', FIRE_FULLMP='False', FIRE_LATE='12', INERT_N='3', EXCH_PASS_OFF='False', PASS_PULL='0.03', PASSIVE='True', PASSIVE_N='3', REPLY_BUFF='True', SHIELD_HOLD='False', SHIELD_HOLD_W='0.1', END_CAP='False', END_CAP_OPS='2000000', END_CAP_LOC='4', END_CAP_REST='2', BFS='False', BFS_K='2', EXCH_W='1.0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("LAST_LIVES = (-1, -1)      # (our life, enemy life) at our previous turn; -1 = none yet\n",
    """LAST_LIVES = (-1, -1)      # (our life, enemy life) at our previous turn; -1 = none yet
PASSIVE = %(PASSIVE)s       # 1 v 1: an enemy parked on one cell through a standoff is planned with 0 MP
PASSIVE_N = %(PASSIVE_N)s       # ... after this many of our turns in a row on the same cell with nobody losing HP
PASSIVE_WD = {}     # walking distance from the passive enemy's cell (PASS_PULL), this turn
EXCH_PASS_OFF = %(EXCH_PASS_OFF)s
PASS_PULL = %(PASS_PULL)s
INERT_N = %(INERT_N)s
FIRE_PULL = %(FIRE_PULL)s     # pull toward the nearest firing cell (walking steps), plans that deal nothing
FIRE_IDLE = %(FIRE_IDLE)s       # ... also for a moving enemy after this many idle turns
FIRE_WD = {}        # walking steps to the nearest cell we can fire on the enemy from, this turn
FIRE_SAFE = %(FIRE_SAFE)s     # the pull stops one walk (our MP) short of the firing cells until the enemy is shown harmless
FIRE_FULLMP = %(FIRE_FULLMP)s  # ... and the reply is planned with its full MP until then
FIRE_LATE = %(FIRE_LATE)s      # ... or until this many idle turns (a draw is close: take the risk)
FIRE_ST = [0.0, 0, False, -1, 1]   # [predicted reply of our last plan, shots it passed, it hit us, our life last turn, pull floor]


def fire_from(ec, mr, m):
    # FIRE_WD = BFS steps from every cell within range 1..mr of `ec` with LoS onto it (our own body ignored)
    FIRE_WD.clear(); own = m.cell.id
    x0, y0 = cxy(ec); frontier = []
    for dx in range(-mr, mr + 1):
        k = mr - abs(dx)
        for dy in range(-k, k + 1):
            if dx == 0 and dy == 0:
                continue
            n = Field.cellFromXY(x0 + dx, y0 + dy)
            if n is None or n.obstacle or (not n.empty and n.id != own):
                continue
            try:
                ok_ = bool(Field.lineOfSight(n.id, ec, [m]))
            except Exception:
                ok_ = bool(Field.lineOfSight(n.id, ec))
            if ok_:
                FIRE_WD[n.id] = 0; frontier.append(n.id)
    nsrc = len(frontier); step = 0
    while frontier and step < 60:
        step += 1; nxt = []
        for c in frontier:
            x, y = cxy(c)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = Field.cellFromXY(x + dx, y + dy)
                if n is None:
                    continue
                nid = n.id
                if nid in FIRE_WD or n.obstacle or (not n.empty and nid != own):
                    continue
                FIRE_WD[nid] = step
                nxt.append(nid)
        frontier = nxt
    return nsrc


def walk_from(src, own):
    # PASSIVE_WD = BFS steps from `src` over walkable cells (our own cell counts as walkable)
    PASSIVE_WD.clear(); PASSIVE_WD[src] = 0
    frontier = [src]; step = 0
    while frontier and step < 60:
        step += 1; nxt = []
        for c in frontier:
            x, y = cxy(c)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = Field.cellFromXY(x + dx, y + dy)
                if n is None:
                    continue
                nid = n.id
                if nid in PASSIVE_WD or n.obstacle or (not n.empty and nid != own):
                    continue
                PASSIVE_WD[nid] = step
                nxt.append(nid)
        frontier = nxt


PASSIVE_ST = [None, None, 0, False, 0]   # (+ turns in a row the enemy carried no effect) [enemy id, its cell at our previous turn, turns in a row on that cell, active now]
""" % sw)
rep("""        A = snapshot(m, [x for x in mine if not x.summoned])
        B = snapshot(enemy, theirs)
""", """        A = snapshot(m, [x for x in mine if not x.summoned])
        B = snapshot(enemy, theirs)
        if PASSIVE and not boss:
            PASSIVE_ST[3] = False
            try:
                ec_ = enemy.cell.id if enemy.cell is not None else None
                if PASSIVE_ST[0] == enemy.id and ec_ is not None and ec_ == PASSIVE_ST[1]:
                    PASSIVE_ST[2] += 1
                else:
                    PASSIVE_ST[2] = 0
                PASSIVE_ST[0] = enemy.id; PASSIVE_ST[1] = ec_
                PASSIVE_ST[4] = 0 if (enemy.effects or []) else PASSIVE_ST[4] + 1
                solo_ = (len([x for x in theirs if not x.summoned and (x.life or 0) > 0]) == 1
                         and len([x for x in mine if not x.summoned]) == 1)
                if solo_ and PASSIVE_ST[2] >= PASSIVE_N and IDLE[0] >= PASSIVE_N:
                    B['mp_live'] = 0; PASSIVE_ST[3] = True
                    PASSIVE_WD.clear()
                    if PASS_PULL and PASSIVE_ST[4] >= INERT_N:
                        walk_from(ec_, m.cell.id)
                    log('V10Z T%d passive enemy (%d turns on cell %d): planned with 0 MP' % (Fight.turn, PASSIVE_ST[2], ec_))
                FIRE_WD.clear()
                if (m.life or 0) < FIRE_ST[3] >= 0:
                    FIRE_ST[2] = True
                elif FIRE_ST[3] >= 0 and FIRE_ST[0] >= 5:
                    FIRE_ST[1] += 1
                FIRE_ST[3] = m.life or 0; FIRE_ST[4] = 1
                if FIRE_PULL and solo_ and ec_ is not None and m.cell is not None and (PASSIVE_ST[3] or IDLE[0] >= FIRE_IDLE):
                    mr_ = max([it.maxr for it in A['items'] if it.offensive and not it.special and it.harms] + [0])
                    nf_ = fire_from(ec_, mr_, m)
                    harmless_ = PASSIVE_ST[4] >= INERT_N or (FIRE_ST[1] >= 1 and not FIRE_ST[2]) or IDLE[0] >= FIRE_LATE
                    if FIRE_SAFE and not harmless_:
                        FIRE_ST[4] = max(1, A['mp_live'])
                        if FIRE_FULLMP and PASSIVE_ST[3]:
                            B['mp_live'] = enemy.maxMP or 0
                    log('V10Z T%d fire pull: %d firing cells (range %d), ours %s steps away, floor %d (passed %d, hit %s)' % (
                        Fight.turn, nf_, mr_, FIRE_WD.get(m.cell.id), FIRE_ST[4], FIRE_ST[1], FIRE_ST[2]))
            except Exception as ex:
                log('V10 passive error ' + type(ex).__name__ + ': ' + str(ex)[:200])
""")
rep("""        self.b_antidote = [it for it in B0['items'] if not it.weapon and it.current_cooldown() <= 1
                           and E_ANTIDOTE in it.types]
""", """        self.b_antidote = [it for it in B0['items'] if not it.weapon and it.current_cooldown() <= 1
                           and E_ANTIDOTE in it.types]
        self.b_dmgbuff = [it for it in B0['items'] if REPLY_BUFF and not it.weapon and it.current_cooldown() <= 1
                          and it.self_cast and it.types & RB_TYPES and E_REMOVE_SHK not in it.types]
""")
rep("""def enemy_reply(cx, A1, B1, our_cell):
""", """REPLY_BUFF = %(REPLY_BUFF)s     # the enemy reply may open with a ready self damage buff (protein) before it shoots
RB_TYPES = {E_BUFF_STR, E_RAW_STR, E_RAW_MAG, E_RAW_SCI, E_RAW_POW}


def enemy_reply(cx, A1, B1, our_cell):
""" % sw)
rep("""        best = (0.0, B0['cell'], [], 1.0)       # (net, enemy cell, items, area factor)
        sab = (state_sig(a), state_sig(b))
        for sig, ec, acts, f in enemy_options(cx, our_cell, tp, mp, amp):
            nk = (sig, sab)
            net = _NETS.get(nk)
            if net is None:
                ta = copy_side(a); tb = copy_side(b); ts = {'tp': 0, 'mp': 0}""", """        best = (0.0, B0['cell'], [], 1.0, None)       # (net, enemy cell, items, area factor, opening buff)
        variants = [(b, tp, None)]
        for bf in (getattr(cx, 'b_dmgbuff', None) or []):
            if bf.cost < tp:
                bb = copy_side(b); apply_item(bf, bb, bb, {'tp': 0, 'mp': 0})
                variants.append((bb, tp - bf.cost, bf))
        for bv, tpv, bf in variants:
          sab = (state_sig(a), state_sig(bv), None if bf is None else bf.id)
          for sig, ec, acts, f in enemy_options(cx, our_cell, tpv, mp, amp):
            nk = (sig, sab)
            net = _NETS.get(nk)
            if net is None:
                ta = copy_side(a); tb = copy_side(bv); ts = {'tp': 0, 'mp': 0}""")
rep("""                net = (a['life'] - ta['life']) - REPLY_RET_W * (b['life'] - tb['life'])""",
    """                net = (a['life'] - ta['life']) - REPLY_RET_W * (bv['life'] - tb['life'])""")
rep("""            if net > best[0]:
                best = (net, ec, acts, f)
        rep = (best[1], best[2], best[3])
        cx.replies[key] = rep
    ec, acts, f = rep""", """            if net > best[0]:
                best = (net, ec, acts, f, bf)
        rep = (best[1], best[2], best[3], best[4])
        cx.replies[key] = rep
    ec, acts, f, bf = rep""")
rep("""    s = {'tp': 0, 'mp': 0}
    for it in acts:
        if it.offensive:
            apply_item(it, b, a, s, f)
        else:
            apply_item(it, b, b, s)
    b['cell'] = ec
    b['used'] = frozenset(it.id for it in acts)""", """    s = {'tp': 0, 'mp': 0}
    if bf is not None:
        apply_item(bf, b, b, s)
    for it in acts:
        if it.offensive:
            apply_item(it, b, a, s, f)
        else:
            apply_item(it, b, b, s)
    b['cell'] = ec
    b['used'] = frozenset([it.id for it in acts] + ([bf.id] if bf is not None else []))""")
rep("""            if REPLY_CUT and cx.cut:
                return 'cut'           # their options were cut by the budget: this leaf saw no reply
""", """            if REPLY_CUT and cx.cut:
                return 'cut'           # their options were cut by the budget: this leaf saw no reply
            if SHIELD_HOLD and cx.last_reply <= 0 and any(st_[0] == 'use' and not st_[1].weapon and st_[1].types & SH_TYPES
                                                          for st_ in plan):
                v -= SHIELD_HOLD_W     # a shield nobody will hit: kept for the exchange (cooldown)
""")
rep("""def enemy_reply(cx, A1, B1, our_cell):
""", """SHIELD_HOLD = %(SHIELD_HOLD)s     # a shield cast on a cell where the predicted reply is 0 costs SHIELD_HOLD_W
SHIELD_HOLD_W = %(SHIELD_HOLD_W)s
SH_TYPES = {E_ABS_SHIELD, E_REL_SHIELD, E_RAW_ABS, E_RAW_REL}


def enemy_reply(cx, A1, B1, our_cell):
""" % sw)
rep("""    acc = [best, evaluated]
""", """    acc = [best, evaluated]
    try:
        capx = END_CAP and System.maxOperations <= END_CAP_OPS
    except Exception:
        capx = False
""")
rep("""        if END_LOCAL and sim['mp'] > 0:
            ends = ends + [c for c in local_ends(cx, c1, sim['mp'], ecell) if c not in ends]
        for e in ends:""", """        if END_LOCAL and sim['mp'] > 0:
            loc_ = [c for c in local_ends(cx, c1, sim['mp'], ecell) if c not in ends]
            if capx:
                ends = ends[:1] + loc_[:END_CAP_LOC] + ends[1:1 + END_CAP_REST]
            else:
                ends = ends + loc_
        elif capx:
            ends = ends[:1 + END_CAP_REST]
        for e in ends:""")
rep("""def enemy_reply(cx, A1, B1, our_cell):
""", """END_CAP = %(END_CAP)s        # small ops budget: few end cells per plan, so more plans get scored
END_CAP_OPS = %(END_CAP_OPS)s
END_CAP_LOC = %(END_CAP_LOC)s
END_CAP_REST = %(END_CAP_REST)s


def enemy_reply(cx, A1, B1, our_cell):
""" % sw)
rep("""        capx = END_CAP and System.maxOperations <= END_CAP_OPS
    except Exception:
        capx = False
""", """        capx = END_CAP and System.maxOperations <= END_CAP_OPS
        bfs = BFS and not capx and System.maxOperations <= END_CAP_OPS
    except Exception:
        capx = False; bfs = False
    jobs = []
""")
rep("""            else:
                ends = ends + loc_
        elif capx:
            ends = ends[:1 + END_CAP_REST]
        for e in ends:""", """            else:
                ends = ends + loc_
        else:
            loc_ = []
            if capx:
                ends = ends[:1 + END_CAP_REST]
        if bfs:
            jobs.append((plan, r, sigb, is_setup, prep, lasting, healable, self_lost, ends, ends[:1] + loc_[:BFS_K]))
            continue
        for e in ends:""")
rep("""    if WIDE_ENDS and tops and not over(0.9):
        # spare operations""", """    if bfs and jobs:
        # breadth first: every plan on its first cells, then the rest of the cells plan by plan
        stop = False
        for pas in (0, 1):
            for plan, r, sigb, is_setup, prep, lasting, healable, self_lost, ends, first in jobs:
                if acc[1] >= 2 and over():
                    stop = True
                    break
                lst = first if pas == 0 else [c for c in ends if c not in first]
                n_end = 0
                for e in lst:
                    n_end += 1
                    if n_end & CHK_E == 0 and over():
                        stop = True
                        break
                    v = score_end(e, plan, r, sigb, is_setup, prep, lasting, healable, self_lost)
                    if v == 'cut':
                        stop = True
                        break
                if stop:
                    break
            if stop:
                break
    if WIDE_ENDS and tops and not over(0.9):
        # spare operations""")
rep("""END_CAP_REST = %(END_CAP_REST)s
""" % sw, """END_CAP_REST = %(END_CAP_REST)s
BFS = %(BFS)s            # small ops budget: end cells scored breadth-first over the plans
BFS_K = %(BFS_K)s
""" % sw)
rep("""        if self_lost > 0:
            v -= k_aggr * self_lost / a_max
""", """        if self_lost > 0:
            v -= k_aggr * self_lost / a_max
        if EXCH_W and B1['life'] > 0 and not (EXCH_PASS_OFF and PASSIVE_ST[3]):
            v -= k_aggr * EXCH_W * cx.last_reply / a_max     # the exchange: their reply weighs like our damage
""")
rep("""BFS = %(BFS)s            # small ops budget""" % sw, """EXCH_W = %(EXCH_W)s       # predicted reply on our life, weighted like the damage we deal now
BFS = %(BFS)s            # small ops budget""" % sw)
rep("""        if IDLE[0] >= (3 if AGGRO <= 1.0 else 1) and d_now > maxr:
            v += ENGAGE_W * pr * AGGRO * (d_now - de)
""", """        if IDLE[0] >= (3 if AGGRO <= 1.0 else 1) and d_now > maxr:
            v += ENGAGE_W * pr * AGGRO * (d_now - de)
        if PASS_PULL and PASSIVE_ST[3] and PASSIVE_WD:
            w0_ = PASSIVE_WD.get(cell0); w1_ = PASSIVE_WD.get(e)
            if w0_ is not None and w1_ is not None:
                v += PASS_PULL * pr * (w0_ - w1_)     # walking distance: detours around obstacles count as progress
        if FIRE_PULL and FIRE_WD and dealt <= 0:
            f0_ = FIRE_WD.get(cell0); f1_ = FIRE_WD.get(e)
            if f0_ is not None and f1_ is not None:
                v += FIRE_PULL * pr * (max(f0_, FIRE_ST[4]) - max(f1_, FIRE_ST[4]))     # walk around the wall to a firing cell
""")
rep("""        log('V10 T%d V=%.3f plans=%d ops=%d dealt=%.0f end_d=%s los=%s reply=%.0f | %s' % (
            Fight.turn, v, n, ops(), info[0], info[1], info[2], info[3] if len(info) > 3 else -1, desc))
""", """        log('V10 T%d V=%.3f plans=%d ops=%d dealt=%.0f end_d=%s los=%s reply=%.0f | %s' % (
            Fight.turn, v, n, ops(), info[0], info[1], info[2], info[3] if len(info) > 3 else -1, desc))
        FIRE_ST[0] = (info[3] or 0) if len(info) > 3 else 0
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
