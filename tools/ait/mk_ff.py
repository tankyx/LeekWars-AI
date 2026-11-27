"""mk_ff.py <base (mk_turret lineage)> <out> [NAME=value ...]: friendly fire in round 4 team fights (2026-11-26).

32 real fights (warm-up 1 + 20 official tests of r4v): about 9% of our damage landed on our own side, almost all of
it iceberg (5,135 on allies against 20,001 on enemies in 105 casts: circle-2 area aimed at the focus, our melee
teammates standing next to it). The plan simulator only checked that the area does not catch OURSELVES.

FF       a damaging area shot (circle / plus / x / square, laser line) is charged, in the plan's damage, for what it
         deals to every allied entity it catches: the item's damage and poison (our STR / MAG, power), x the area
         factor, x FF_W (allied summons x FF_BULB, our turret x 2). Plans whose ally cost passes FF_MAX x what the
         shot deals the enemy are dropped. The leftover spender (attacks after the plan) skips such shots too.
Switches: FF=True FF_W=1.0 FF_BULB=0.3 FF_MAX=0.5"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(FF='True', FF_W='1.0', FF_BULB='0.3', FF_MAX='0.5')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def self_hit(it, frm, tgt):\n", '''FF = %(FF)s              # area shots: damage on our own entities counts against the plan
FF_W = %(FF_W)s            # ... x this
FF_BULB = %(FF_BULB)s         # ... allied summons x this
FF_MAX = %(FF_MAX)s          # ... plan dropped when the ally cost of one shot passes this x its damage on the enemy
ALLY_TUR = [None]       # cell of our turret this turn (counts x 2)


def laser_hit(it, frm, tgt, c):
    """Cell c lies on the laser line cast from frm through tgt, within the item's range."""
    fx, fy = cxy(frm); tx, ty = cxy(tgt); qx, qy = cxy(c)
    if fx == tx:
        if qx != fx or (qy - fy) * (ty - fy) <= 0:
            return False
    elif fy == ty:
        if qy != fy or (qx - fx) * (tx - fx) <= 0:
            return False
    else:
        return False
    d = abs(qx - fx) + abs(qy - fy)
    return it.minr <= d <= it.maxr


def shot_dmg(it, A, f):
    cur = A['cur']; pw = 1 + A.get('power', 0) / 100.0
    st = 1 + max(0, cur.get('strength', 0) or 0) / 100.0; mg = 1 + max(0, cur.get('magic', 0) or 0) / 100.0
    v = 0.0
    for t, a, turns, nonstack, onc in it.fx:
        if onc:
            continue
        if t == E_DAMAGE:
            v += a * st * pw
        elif t == E_POISON:
            v += 0.7 * a * max(1, turns) * mg * pw
    return v * f


def ff_cost(it, A, frm, tgt):
    """Damage-equivalent cost of the shot on our own entities (0 when it catches none)."""
    if not FF or not it.harms or not ALLY_ENTS:
        return 0.0
    line = it.area == 2
    if not it.splash and not line:
        return 0.0
    g = 0
    for e in it.effects:
        if e[0] in (E_DAMAGE, E_POISON):
            g |= (e[4] if e[4] is not None else 31)
    if not (g & T_ALLY):
        return 0.0
    tot = 0.0
    for c, sm in ALLY_ENTS:
        if not (g & (T_SUMMON if sm else T_LEEK)):
            continue
        f = (1.0 if laser_hit(it, frm, tgt, c) else 0.0) if line else in_area(it.area, tgt, c)
        if f <= 0:
            continue
        w = FF_BULB if sm else (2.0 if c == ALLY_TUR[0] else 1.0)
        tot += w * shot_dmg(it, A, f)
    return FF_W * tot


def self_hit(it, frm, tgt):
''' % sw)
# plan simulator: the direct and the splash branches
rep('''                if it.harms and self_hit(it, cell, tgt):
                    return None
                dealt += apply_item(it, A, B, sim)
                if A['life'] <= 0 and B['life'] > 0:
                    return None            # damage return would kill us on our own turn
''', '''                if it.harms and self_hit(it, cell, tgt):
                    return None
                b0 = B['life']
                d_ = apply_item(it, A, B, sim)
                fc = ff_cost(it, A, cell, tgt) if FF else 0.0
                if fc > 0 and fc > FF_MAX * max(1.0, d_) and B['life'] > 0:
                    return None            # more harm to our side than to theirs
                dealt += d_ - fc
                if A['life'] <= 0 and B['life'] > 0:
                    return None            # damage return would kill us on our own turn
''')
rep('''                if f <= 0 or (it.harms and self_hit(it, cell, tgt)):
                    return None
                dealt += apply_item(it, A, B, sim, f)
''', '''                if f <= 0 or (it.harms and self_hit(it, cell, tgt)):
                    return None
                d_ = apply_item(it, A, B, sim, f)
                fc = ff_cost(it, A, cell, tgt) if FF else 0.0
                if fc > 0 and fc > FF_MAX * max(1.0, d_) and B['life'] > 0:
                    return None
                dealt += d_ - fc
''')
# leftover spender: skip shots that hurt our side
rep('''                if return_kills(it, tgt_ent):
                    continue
                if it.weapon:
                    if (m.weapon is None or m.weapon.id != it.id):''', '''                if return_kills(it, tgt_ent):
                    continue
                if FF and A is not None:
                    fc = ff_cost(it, A, m.cell.id, ecell)
                    if fc > 0 and fc > FF_MAX * shot_dmg(it, A, 1.0):
                        continue
                if it.weapon:
                    if (m.weapon is None or m.weapon.id != it.id):''')
# our turret's cell, each turn
rep("        ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]\n        sup_pre = ''\n",
    "        ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]\n"
    "        try:\n"
    "            _at = Fight.getAlliedTurret()\n"
    "            ALLY_TUR[0] = _at.cell.id if (_at is not None and _at.cell is not None) else None\n"
    "        except Exception:\n"
    "            ALLY_TUR[0] = None\n"
    "        sup_pre = ''\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
