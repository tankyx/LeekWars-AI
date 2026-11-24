"""mk_aoe.py <base (wide-refactored)> <out> [AOE_AWARE=True AOE_FF=1.5]: everyone in a blast counts.

28 real 8 v 8 fights: our area weapons put 181 damage a fight on our own allies (9% of what we deal; top-10 farmers 59,
2.8%), our bazooka catches an ally on 12% of its shots (they 5%) and two enemy leeks on 16% (they 23-31%). The plan
simulator only saw the focus in the blast. Now every area shot of a plan is credited with the other enemy leeks and bulbs
it catches and charged AOE_FF x the damage on allies in it; leftover shots that would hurt allies more than enemies are
skipped."""
import os
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(AOE_AWARE='True', AOE_FF='1.5')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("WIDE_PLANS = ", '''AOE_AWARE = %(AOE_AWARE)s       # area shots: other enemies in the blast count for, allies in it count against
AOE_FF = %(AOE_FF)s           # weight of the damage on an allied leek (allied summons x0.3)
ALLY_ENTS = []         # (cell, is summon) of our team's other entities this turn (set in turn())
ENEMY_BULBS = []       # cells of the enemy summons this turn


def aoe_side(cx, plan):
    """HP the area shots of `plan` put on the other enemy leeks / bulbs they catch, minus AOE_FF x what they put on allies."""
    tot = 0.0
    for s in plan:
        if s[0] != 'use':
            continue
        it = s[1]
        if not (it.offensive and it.splash and it.harms):
            continue
        d1 = cx.aoe_d.get(it.id)
        if d1 is None:
            d1 = cx.aoe_d[it.id] = apply_item(it, copy_side(cx.A0), copy_side(cx.B0), {'tp': 0, 'mp': 0})
        if d1 <= 0:
            continue
        t = s[2]
        for O, _ in cx.others:
            f = in_area(it.area, t, O['cell'])
            if f > 0:
                tot += f * d1
        for c in ENEMY_BULBS:
            f = in_area(it.area, t, c)
            if f > 0:
                tot += BULB_W * f * d1
        for c, summ in ALLY_ENTS:
            f = in_area(it.area, t, c)
            if f > 0:
                tot -= AOE_FF * f * d1 * (0.3 if summ else 1.0)
    return tot


def blast_bad(it, tcell):
    """Leftover shot: would this area item aimed at `tcell` weigh more on our allies than on the enemies it catches?"""
    if not (it.splash and it.harms):
        return False
    m = me(); bad = 0.0; good = 0.0
    for a in Fight.getAliveAllies():
        if a.id == m.id or a.cell is None:
            continue
        f = in_area(it.area, tcell, a.cell.id)
        if f > 0:
            bad += AOE_FF * f * (0.3 if a.summoned else 1.0)
    if bad <= 0:
        return False
    for e in Fight.getAliveEnemies():
        if e.cell is None:
            continue
        f = in_area(it.area, tcell, e.cell.id)
        if f > 0:
            good += f * (BULB_W if e.summoned else 1.0)
    return bad >= good


WIDE_PLANS = ''' % sw)
rep("        self.n_wide = 0                   # end cells scored by the wide pass\n",
    "        self.n_wide = 0                   # end cells scored by the wide pass\n"
    "        self.aoe_d = {}                   # AOE_AWARE: item id -> its direct damage at full power\n")
rep("        self_lost = max(0.0, A['life'] - A1['life'])\n        n_end = 0; pbest = None\n",
    "        self_lost = max(0.0, A['life'] - A1['life'])\n"
    "        if AOE_AWARE and (cx.others or ALLY_ENTS or ENEMY_BULBS):\n"
    "            lasting += aoe_side(cx, plan)\n"
    "        n_end = 0; pbest = None\n")
rep("        mine = [x for x in Fight.getAliveAllies()]\n",
    "        mine = [x for x in Fight.getAliveAllies()]\n"
    "        ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != m.id and x.cell is not None]\n")
rep("        bulbs = [bulb_side(x) for x in theirs if x.summoned and (x.life or 0) > 0 and x.cell is not None]\n",
    "        bulbs = [bulb_side(x) for x in theirs if x.summoned and (x.life or 0) > 0 and x.cell is not None]\n"
    "        ENEMY_BULBS[:] = [bs['cell'] for bs in bulbs]\n")
rep("                if return_kills(it, tgt_ent):\n                    continue\n                if it.weapon:\n",
    "                if return_kills(it, tgt_ent):\n                    continue\n"
    "                if AOE_AWARE and blast_bad(it, ecell):\n                    continue\n                if it.weapon:\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
