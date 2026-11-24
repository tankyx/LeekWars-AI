"""mk_two.py <base file (wide-refactored, see mk_wide.py)> <out file> [NAME=value ...]: two-turn scoring.

TEAM_SHARE  team fights: the damage we expect on a cell follows what real leeks do (28 real 8 v 8 fights of AI tournament
            round 2, 33,688 attacker x target pairs): a leek hits a given opponent on 55% / 42% / 28% / 15% / 2% of its turns
            at 1-4 / 5-8 / 9-12 / 13-17 / 18+ cells when that opponent is its nearest one, x0.65 / x0.45 / x0.25 for its
            2nd / 3rd / 4th+ nearest, and twice as often under 40% life. Before: the focus' best reply at 100% plus 60% of
            every other enemy's full burst within its reach (predicted 259 a turn, real 85).
STRIKE2     every scored end cell also gets the best strike we could make from it NEXT turn, on any enemy leek, with real
            geometry (walk, range, launch line, line of sight), next turn's TP, the items ready by then and the stats the
            plan leaves. This is where the spare operations go (a walk per end cell + a strike table per cell in reach).
Switches: TEAM_SHARE=True STRIKE2=True STRIKE_W=0.5 STRIKE_KILL=0.5 TEAM_DMG_CAL=0.5"""
import os
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(TEAM_SHARE='True', STRIKE2='True', STRIKE_W='0.5', STRIKE_KILL='0.5', TEAM_DMG_CAL='0.5')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("WIDE_PLANS = ", '''TEAM_SHARE = %(TEAM_SHARE)s      # team fights: expected damage per enemy = its damage x the measured chance that it hits us
TEAM_DMG_CAL = %(TEAM_DMG_CAL)s     # other enemies: their full-TP burst (range only) -> what a hit really costs (194-419 a turn measured)
FOCUS_SHARE = (0.75, 0.5, 0.35, 0.2)   # the focus' exact best reply x the chance it picks us (we are its nearest / 2nd / 3rd / 4th+)
STRIKE2 = %(STRIKE2)s         # score every end cell with the best strike we can make from it next turn, on any enemy leek
STRIKE_W = %(STRIKE_W)s        # next turn's strike relative to damage dealt now (they move in between)
STRIKE_KILL = %(STRIKE_KILL)s     # a strike that would kill: this much more, in target-max-life units
ALLY_CELLS = []        # cells of our team's other leeks this turn (set in turn())


def p_hit(d, rk, low):
    """Chance that a leek hits a given opponent in its turn: distance at its turn start, opponents nearer to it, low life."""
    b = 0.55 if d <= 4 else (0.42 if d <= 8 else (0.28 if d <= 12 else (0.15 if d <= 17 else 0.02)))
    b *= (1.0, 0.65, 0.45, 0.25)[min(rk, 3)]
    return min(0.9, b * (1.6 if low else 0.85))


def n_nearer(ds, d):
    """How many of the sorted distances `ds` are under d."""
    n = 0
    for x in ds:
        if x >= d:
            break
        n += 1
    return n


def strike_ctx(cx, A1, plan, sim):
    """What a plan leaves for next turn, shared by its end cells: the items ready by then, the damage of one use of
    each on every enemy leek with the stats we will have, and the table cell -> best strike (filled on demand)."""
    used = {}
    for s in plan:
        if s[0] == 'use':
            used[s[1].id] = 1
    ready = [it for it in cx.a_off if not it.is_si and (it.weapon or (it.cooldown <= 1 if it.id in used else it.current_cooldown() <= 1))]
    cur = A1['cur']
    key = (tuple(it.id for it in ready), int(cur.get('strength', 0) or 0), int(cur.get('magic', 0) or 0),
           int(cur.get('science', 0) or 0), int(A1.get('power', 0) or 0), sim['weapon'])
    st = cx.sm.get(key)
    if st is None:
        tgs = []
        for T in [cx.B0] + [O for O, _ in cx.others]:
            if T.get('invincible') or T['life'] <= 0:
                continue
            dm = {}; mr = 0
            for it in ready:
                c = copy_side(A1); t = copy_side(T)
                dm[it.id] = apply_item(it, c, t, {'tp': 0, 'mp': 0})
                if dm[it.id] > 0 and it.maxr > mr:
                    mr = it.maxr
            if mr > 0:
                tgs.append((T, dm, mr))
        st = cx.sm[key] = {'i': len(cx.sm), 'ready': ready, 'tgs': tgs, 'S': {}, 'tp': cx.A0['tp_live'], 'w': sim['weapon']}
    return st


def strike_cell(st, x):
    """Best strike from cell x next turn: share of a target's max life taken (a kill counts STRIKE_KILL more)."""
    v = st['S'].get(x)
    if v is None:
        v = 0.0
        for T, dm, mr in st['tgs']:
            tc = T['cell']
            if x == tc or dist(x, tc) > mr:
                continue
            acts = pack(x, tc, st['ready'], st['tp'], st['w'], dm, 'ratio', tag=('s2', st['i'], T['id']))
            if not acts:
                continue
            d = 0.0
            for it in acts:
                d += dm[it.id]
            s = min(d, T['life']) / max(1.0, T['max'])
            if d >= T['life']:
                s += STRIKE_KILL
            if s > v:
                v = s
        st['S'][x] = v
    return v


def strike_next(cx, st, e, mp):
    """Best strike within next turn's walk of end cell e."""
    k = (st['i'], e)
    v = cx.sn.get(k)
    if v is None:
        r = cx.bfs.get(e)
        if r is None:
            r = cx.bfs[e] = reachable(e, mp)
        v = 0.0
        for x in r:
            s = strike_cell(st, x)
            if s > v:
                v = s
        cx.sn[k] = v
    return v


WIDE_PLANS = ''' % sw)
rep("        self.n_wide = 0                   # end cells scored by the wide pass\n",
    "        self.n_wide = 0                   # end cells scored by the wide pass\n"
    "        self.ally_df = None               # TEAM_SHARE: sorted distances focus -> our other leeks\n"
    "        self.ally_d = None                # TEAM_SHARE: the same per other enemy leek\n"
    "        self.sm = {}                      # STRIKE2: (ready items, stats, weapon) -> strike table\n"
    "        self.sn = {}                      # STRIKE2: (table, end cell) -> best strike next turn\n"
    "        self.bfs = {}                     # STRIKE2: end cell -> cells within next turn's walk\n")
rep("    global LAST_CX\n    LAST_CX = cx\n",
    "    global LAST_CX\n    LAST_CX = cx\n"
    "    if TEAM_SHARE and ALLY_CELLS:\n"
    "        cx.ally_df = sorted(dist(B['cell'], c) for c in ALLY_CELLS)\n"
    "        cx.ally_d = [sorted(dist(O['cell'], c) for c in ALLY_CELLS) for O, _ in cx.others]\n")
# other enemies: full burst x measured hit chance (instead of a flat 60%)
rep("            cx.oth[key] = v\n        tot += v\n    return OTHERS_W * tot\n",
    "            cx.oth[key] = v\n"
    "        if cx.ally_d is not None and v > 0:\n"
    "            v *= p_hit(d, n_nearer(cx.ally_d[k], d), a['life'] < 0.4 * a['max']) * TEAM_DMG_CAL / OTHERS_W\n"
    "        tot += v\n    return OTHERS_W * tot\n")
# the focus: its exact best reply x the chance it picks us
rep("    a, b, ec = enemy_reply(cx, A1, B1, our_cell)\n    if READY_ON:\n",
    "    a, b, ec = enemy_reply(cx, A1, B1, our_cell)\n"
    "    if cx.ally_df is not None:\n"
    "        took = A1['life'] - a['life']\n"
    "        if took > 0:\n"
    "            sh = FOCUS_SHARE[min(3, n_nearer(cx.ally_df, dist(cx.B0['cell'], our_cell)))]\n"
    "            if A1['life'] < 0.4 * A1['max']:\n"
    "                sh = min(1.0, sh * 1.4)\n"
    "            a['life'] = A1['life'] - took * sh\n"
    "    if READY_ON:\n")
# the strike term, per scored end cell
rep("        acc[1] += 1\n        if dealt > 0:\n            cx.n_atk += 1\n",
    "        if STRIKE2 and B1['life'] > 0 and not over(0.95):\n"
    "            if sigb[1] is None:\n"
    "                sigb[1] = strike_ctx(cx, A1, plan, sim)\n"
    "            v += STRIKE_W * k_aggr * strike_next(cx, sigb[1], e, mp_next)\n"
    "        acc[1] += 1\n        if dealt > 0:\n            cx.n_atk += 1\n")
rep("        sigb = [None]              # memo key part shared by the plan's end cells, built at the first leaf\n",
    "        sigb = [None, None]        # [memo key part shared by the plan's end cells, its strike set-up], built at the first leaf\n")
rep("    acc = [best, evaluated]\n", "    acc = [best, evaluated]\n    mp_next = max(0, int(A.get('mp_live', mp0) or 0))\n")
rep("        mine = [x for x in Fight.getAliveAllies()]\n",
    "        mine = [x for x in Fight.getAliveAllies()]\n"
    "        ALLY_CELLS[:] = [x.cell.id for x in mine if not x.summoned and x.id != m.id and x.cell is not None]\n")
rep("        k_search = cpu_ms()\n        cxl = LAST_CX\n",
    "        k_search = cpu_ms()\n        cxl = LAST_CX\n"
    "        if cxl is not None and (cxl.sm or cxl.ally_df is not None):\n"
    "            log('V10T T%d stop %d tables %d cells %d walks %d allies %d' % (Fight.turn, OPS_STOP, len(cxl.sm),\n"
    "                sum(len(s['S']) for s in cxl.sm.values()), len(cxl.bfs), len(ALLY_CELLS)))\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
