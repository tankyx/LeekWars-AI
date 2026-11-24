"""mk_chip.py <base (wide-refactored)> <out> [CHIP_AIM=True]: area and target awareness for self / support chips.

28 real 8 v 8 fights: our vampirization healed 0 in 35 casts (its heal lands on the caster multiplied by the enemies caught
in its plus-shaped area; we cast it on our own cell with nobody in it: 6 TP wasted 5.6 times a fight on that build); our
thorn (damage return, circle of 1, lands on caster and allies) covered an ally on 7% of casts, the top-10's on 31%.
Engine rule (Attack.java): an effect lands on every entity of the area its target flags allow; an on-caster effect flagged
"multiplied by targets" is applied to the caster x the number of such entities, the caster not counted.
Now a support chip with an area is aimed at the cell (in range, launch line, line of sight) that catches the most of
what it wants: us (when it can land on us), +0.5 per allied leek, +0.15 per allied summon, -1 per enemy leek that would
receive the effect, +1 per target of a multiplied effect. A multiplied chip with no target in any aim is not cast."""
import os
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(CHIP_AIM='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


have_ally = 'ALLY_ENTS = []' in src
rep("WIDE_PLANS = ", '''CHIP_AIM = %s        # support chips with an area: aimed where they catch the most allies / multiplied targets, never on enemies
ENEMY_ENTS = []        # (cell, is summon) of the enemy entities this turn (set in turn())
%s_AIMC = {}             # (item id, cast cell) -> (aim cell, targets of its multiplied effects or -1, score); cleared every turn
_AREA_R = {3: 1, 4: 2, 5: 3, 6: 2, 7: 3, 8: 1, 9: 2, 10: 3, 11: 1, 12: 2}


def support_aim(it, cell):
    """Best aim cell for support item `it` cast from `cell`: (aim, n, score); n = targets caught by its
    multiplied-by-targets effects (-1 when it has none)."""
    k = (it.id, cell)
    r = _AIMC.get(k)
    if r is not None:
        return r
    R = _AREA_R.get(it.area, 0)
    mult = []; plain = []
    for e in it.effects:
        mo = e[5] or 0
        if mo & 4:
            if mo & 2:
                mult.append(e)
        else:
            plain.append(e)
    if R == 0 or (not mult and not plain):
        r = _AIMC[k] = (cell, -1, 0.0)
        return r
    on_self = False
    for e in plain:
        g = e[4] if e[4] is not None else 31
        if (g & T_CASTER) and (g & T_LEEK):
            on_self = True
    cands = [cell]
    centers = [cell] if (on_self or not mult) else [c for c, sm in ENEMY_ENTS]
    for cc in centers:
        x0, y0 = cxy(cc)
        for dx in range(-R, R + 1):
            for dy in range(-R, R + 1):
                n_ = Field.cellFromXY(x0 + dx, y0 + dy)
                if n_ is None or n_.obstacle:
                    continue
                t = n_.id
                _XY[t] = (x0 + dx, y0 + dy)
                if in_area(it.area, t, cc) > 0 and t not in cands:
                    cands.append(t)
    best = None
    for t in cands:
        if dist(cell, t) > it.maxr or dist(cell, t) < it.minr:
            continue
        s = 0.0; n = 0
        for e in plain:
            g = e[4] if e[4] is not None else 31
            if (g & T_CASTER) and (g & T_LEEK) and in_area(it.area, t, cell) > 0:
                s += 1.0
            if g & T_ALLY:
                for c, sm in ALLY_ENTS:
                    if (g & (T_SUMMON if sm else T_LEEK)) and in_area(it.area, t, c) > 0:
                        s += 0.15 if sm else 0.5
            if g & T_ENEMY:
                for c, sm in ENEMY_ENTS:
                    if (g & (T_SUMMON if sm else T_LEEK)) and in_area(it.area, t, c) > 0:
                        s -= 0.3 if sm else 1.0
        for e in mult:
            g = e[4] if e[4] is not None else 31
            for lst, fl in ((ENEMY_ENTS, T_ENEMY), (ALLY_ENTS, T_ALLY)):
                if g & fl:
                    for c, sm in lst:
                        if (g & (T_SUMMON if sm else T_LEEK)) and in_area(it.area, t, c) > 0:
                            n += 1
        s += n
        if best is not None and not (s > best[2] + 1e-9):
            continue
        if t != cell:
            d, los, line, diag = geo(cell, t)
            if not launch_geo(it.launch, line, diag) or (it.los and not los):
                continue
        best = (t, n, s)
    if best is None:
        best = (cell, 0, 0.0)
    if not mult:
        best = (best[0], -1, best[2])
    _AIMC[k] = best
    return best


def aim_ok(it, cell):
    """False for a chip whose effect is multiplied by the targets it catches when no aim catches any."""
    return support_aim(it, cell)[1] != 0


def retarget(plan, cell0):
    """Self casts of a plan (all made from the start cell) moved to their best aim cell."""
    out = None
    for i, s in enumerate(plan):
        if s[0] == 'use' and s[2] == cell0 and s[1].self_cast and not s[1].weapon:
            a = support_aim(s[1], cell0)[0]
            if a != cell0:
                if out is None:
                    out = list(plan)
                out[i] = ('use', s[1], a)
    return plan if out is None else out


WIDE_PLANS = ''' % (sw['CHIP_AIM'], '' if have_ally else 'ALLY_ENTS = []         # (cell, is summon) of our team\'s other entities this turn (set in turn())\n'))
rep("    selfish = [it for it in ready_self if useful_now(it, A, B, cx)]\n",
    "    selfish = [it for it in ready_self if useful_now(it, A, B, cx) and (not CHIP_AIM or aim_ok(it, cell0))]\n")
rep("    seen = {}; by_g = {}\n    p1_stop = ops() + OPS_STOP * 0.2\n",
    "    if CHIP_AIM:\n        plans = [retarget(p, cell0) for p in plans]\n    seen = {}; by_g = {}\n    p1_stop = ops() + OPS_STOP * 0.2\n")
rep("        if it.cost <= m.tp and it.cooldown_now() == 0:\n            r = m.useChipOnCell(it.obj, m.cell.id) if not it.weapon else None\n",
    "        if it.cost <= m.tp and it.cooldown_now() == 0:\n"
    "            if CHIP_AIM and not it.weapon and not aim_ok(it, m.cell.id):\n                continue\n"
    "            r = m.useChipOnCell(it.obj, support_aim(it, m.cell.id)[0] if CHIP_AIM else m.cell.id) if not it.weapon else None\n")
rep("        theirs = [x for x in Fight.getAliveEnemies()]\n",
    "        theirs = [x for x in Fight.getAliveEnemies()]\n"
    "        ENEMY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in theirs if x.cell is not None and (x.life or 0) > 0]\n"
    "        _AIMC.clear()\n" + ("" if have_ally else
    "        ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]\n"))
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw, 'ALLY_ENTS already there:', have_ally)
