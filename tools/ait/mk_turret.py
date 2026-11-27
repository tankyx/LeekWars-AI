"""mk_turret.py <base (mk_support lineage)> <out> [NAME=value ...]: the turret of round 4 team fights (2026-11-26).

Warm-up 1 of round 4 (12 of our fights): each farmer plays ONE leek of the template in a 6 v 6 of random farmers,
and each team has a static turret (life 1161, STR 268, TP 16, MP 0). The engine counts a team dead when its turret
dies (Team.isDead): 8 of the 11 decided fights ended on a turret kill. Our file did not know: the turret was an
enemy leek like the others (team focus = lowest effective life / reach / damage), 11% of our damage went on it.

TURRET_W   the enemy turret's focus score (lower = chosen) is divided by this: preferred whenever it is in reach.
TUR_SUP    support casts on our own turret are worth this many times a leek's (losing it loses the fight).
TUR_LATE   from this turn the turret weight grows by 1/TUR_RAMP of itself per turn (20 official tests of r4u: 10 of
           20 ran to turn 64, often with neither turret touched) ...
TUR_WALK   ... and once it is late, a leek with no enemy leek in reach walks to the enemy turret (its focus at any
           distance) instead of its nearest enemy.
TUR_FORCE  from this turn the enemy turret is our focus at any distance (20 tests of r4v: 5 draws at turn 64, the
           enemy turret healed back up to 2,209 and our leek still focused enemy leeks after turn 40); 0 = off.
Switches: TURRET_W=3.0 TUR_SUP=2.0 TUR_LATE=20 TUR_RAMP=10 TUR_WALK=True TUR_FORCE=0"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(TURRET_W='3.0', TUR_SUP='2.0', TUR_LATE='20', TUR_RAMP='10', TUR_WALK='True', TUR_FORCE='0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def focus_enemy():\n",
    '''TURRET_W = %(TURRET_W)s         # team fights with turrets: the enemy turret's focus score / this (its death ends the fight)
TUR_SUP = %(TUR_SUP)s          # support on our own turret: x this
TUR_LATE = %(TUR_LATE)s          # from this turn the turret weight grows (draws at turn 64)
TUR_RAMP = %(TUR_RAMP)s          # ... by 1/this of itself per turn
TUR_WALK = %(TUR_WALK)s        # ... and late, with no enemy leek in reach, walk to the enemy turret
TUR_FORCE = %(TUR_FORCE)s         # from this turn the enemy turret is the focus at any distance (0 = off)


def turret_w():
    return TURRET_W * (1.0 + max(0, (Fight.turn or 0) - TUR_LATE) / float(TUR_RAMP))


def turret_id(enemy=True):
    try:
        t = Fight.getEnemyTurret() if enemy else Fight.getAlliedTurret()
        return None if t is None else t.id
    except Exception:
        return None


def focus_enemy():
''' % sw)
rep("        sc = eff / (1.0 + 0.5 * reach) / (1.0 + dmg / 1000.0)\n",
    "        sc = eff / (1.0 + 0.5 * reach) / (1.0 + dmg / 1000.0)\n"
    "        if e.id == ET[0]:\n"
    "            sc /= turret_w()\n")
rep("    mine = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None]\n    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]\n    vul = [e for e in foes if not invincible(e)]     # boss phases",
    "    ET[0] = turret_id(True)\n"
    "    if TUR_FORCE and ET[0] is not None and (Fight.turn or 0) >= TUR_FORCE:\n"
    "        tf = next((e for e in Fight.getAliveEnemies() if e.id == ET[0] and e.cell is not None and (e.life or 0) > 0), None)\n"
    "        if tf is not None:\n"
    "            return tf\n"
    "    mine = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None]\n    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]\n    vul = [e for e in foes if not invincible(e)]     # boss phases")
rep("def turret_id(enemy=True):\n", "ET = [None]\n\n\ndef turret_id(enemy=True):\n")
# support: our turret counts double
rep("    if a.summoned:\n        v *= 0.3\n    return v\n",
    "    if a.summoned:\n        v *= 0.3\n"
    "    elif side == T_ALLY and a.id == AT[0]:\n        v *= TUR_SUP\n    return v\n")
rep("def ally_support(pre):\n", "AT = [None]\n\n\ndef ally_support(pre):\n")
rep("    its = sup_items(m)\n    if not its:\n        return ''\n",
    "    its = sup_items(m)\n    if not its:\n        return ''\n    AT[0] = turret_id(False)\n")
rep("""    m = me()
    if best is not None and dist(m.cell.id, best.cell.id) <= (m.maxMP or 6) + 12:
        return best
    return main_enemy()
""", """    m = me()
    if best is not None and dist(m.cell.id, best.cell.id) <= (m.maxMP or 6) + 12:
        return best
    if TUR_WALK and ET[0] is not None and (Fight.turn or 0) >= TUR_LATE:
        tur = next((e for e in foes if e.id == ET[0]), None)
        near = [e for e in foes if e.id != ET[0] and dist(m.cell.id, e.cell.id) <= (m.maxMP or 6) + 10]
        if tur is not None and not near:
            return tur
    return main_enemy()
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
