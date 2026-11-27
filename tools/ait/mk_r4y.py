"""mk_r4y.py <base (mk_blaser lineage)> <out> [NAME=value ...]: two round-4 fixes from the top-20 comparison (2026-11-26).

All our saved round-4 fights, top-20 entries vs us, per build:
- ally heal per leek-fight: mage 1,158 vs 310 (356 with the b_laser line heals of r4x). Top mages heal allies with
  drip (area circle 2, heal on every entity in it, range 2-6) and antidote; mk_support left drip out of the support
  step (a "self" chip the planner casts on us).
- share of our damage on the enemy turret: mage 9% vs 17%, healer 18% vs 29%, tank 7% vs 30%, agility 13% vs 43%
  (agility: 3,231 vs 1,271 on enemy leeks). The focus prefers the turret whenever it is in reach.

DRIP_SUP   area heal chips the planner casts on us (drip) join the support step: aimed at an ally's cell, valued on
           every entity in the area (allies + us count, enemies healed subtract).
TUR_NEAR   before TUR_LATE, the turret's focus bonus (TURRET_W) only applies when no enemy leek is within our reach
           this turn (MP + our longest range); otherwise it is scored like a leek.
Switches: DRIP_SUP=True TUR_NEAR=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(DRIP_SUP='True', TUR_NEAR='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("        if it.self_cast and it.area not in (1, 2, 13):\n            continue                 # area heal on ourselves (drip): the planner's\n",
    "        if it.self_cast and it.area not in (1, 2, 13) and not (DRIP_SUP and E_HEAL in it.types):\n"
    "            continue                 # area self chips stay the planner's (drip joins with DRIP_SUP)\n")
rep("def sup_items(m):\n", '''DRIP_SUP = %(DRIP_SUP)s        # area heal chips (drip) join the support step, aimed at allies
TUR_NEAR = %(TUR_NEAR)s        # before TUR_LATE: the turret bonus only with no enemy leek in our reach this turn


def my_reach(m):
    r = 0
    for x in list(m.weapons or []) + list(m.chips or []):
        try:
            if x is not None and any(f.type in (1, 13) for f in (x.features or [])):
                r = max(r, x.maxRange or 0)
        except Exception:
            pass
    return (m.mp or 0) + r


def sup_items(m):
''' % sw)
rep('''        if e.id == ET[0]:
            sc /= turret_w()
''', '''        if e.id == ET[0]:
            if not (TUR_NEAR and (Fight.turn or 0) < TUR_LATE and near_leek):
                sc /= turret_w()
''')
rep("    ET[0] = turret_id(True)\n", "    ET[0] = turret_id(True)\n    near_leek = False\n")
rep("    if len(mine) <= 1 or len(foes) <= 1:\n        return main_enemy()\n    best = None; bs = None\n",
    "    if len(mine) <= 1 or len(foes) <= 1:\n        return main_enemy()\n"
    "    if TUR_NEAR and ET[0] is not None:\n"
    "        mr = my_reach(me())\n"
    "        near_leek = any(e.id != ET[0] and dist(me().cell.id, e.cell.id) <= mr for e in foes)\n"
    "    best = None; bs = None\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
