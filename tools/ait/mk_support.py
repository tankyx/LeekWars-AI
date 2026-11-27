"""mk_support.py <base (ait_r3g lineage)> <out> [NAME=value ...]: team support for round 4 (4 v 4, 2026-11-26).

Local audit of the live file on the round 4 kit (4 fights, kit_audit.py 10): never cast = grapple (2 builds), loam
(2 builds: lands on allies only), mutation (2 builds: nova vitality, outside the planner), rampart (2 builds: min range
2, so never on the caster); the science / wisdom healer build spent its turns on alteration and knowledge and never
healed an ally. The planner only plans casts on ourselves or on the focus.

SUPPORT   ally support with chips whose effects land on allied leeks: heal (regeneration, antidote's heal), heal over
          time (vaccine), vitality (loam, armoring), nova vitality in an area (mutation: allies in, enemies out),
          antidote on poison, relative / absolute shields (rampart). Value in life points:
            heal          min(heal, missing life) (x1.3 when the ally may die next round)
            heal / turn   min(heal x turns, missing + 0.5 x danger x turns) x 0.8
            vitality      amount x 0.9; nova vitality amount x 0.5 per ally in the area, enemies in it subtract
            antidote      poison still to tick on the ally + its heal
            shields       relative % x danger x turns (absolute: min(value, danger) x turns x 0.8)
          danger = SUP_DMG per enemy leek within its MP + 7 cells of the ally.
          Before the search (pre): casts whose value per TP >= SUP_PRE x our best damage per TP; one move allowed to
          get in range when the value per TP is twice that. After the plan (post): any cast worth >= SUP_MIN per TP.
          Only with another allied leek alive (free-for-all and solo fights unchanged).
GRAPPLE   grapple (attract the first entity in line toward the aimed cell) as an attack opener: from cell c in line
          with the focus (LoS, no entity between), the focus is pulled to the aimed cell k cells from us and the best
          pack is cast on it there; the leaf scores the reply from its new cell.
Switches: SUPPORT=True SUP_PRE=1.0 SUP_MIN=10 SUP_DMG=180 GRAPPLE=True GRAP_CELLS=8"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(SUPPORT='True', SUP_PRE='1.0', SUP_MIN='5', SUP_DMG='180', GRAPPLE='True', GRAP_CELLS='8')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


SUPPORT_CODE = '''SUPPORT = %(SUPPORT)s          # team fights: heal / shield / antidote / vitality chips on allied leeks (mk_support)
SUP_PRE = %(SUP_PRE)s           # before the search: value per TP >= this x our best damage per TP
SUP_MIN = %(SUP_MIN)s            # after the plan: value per TP >= this
SUP_DMG = %(SUP_DMG)s           # danger on an ally: this much per enemy leek within its MP + 7 cells
E_NOVA_VIT = 45
SUP_TYPES = {E_HEAL, E_VITALITY, E_NOVA_VIT, E_ANTIDOTE, E_REL_SHIELD, E_ABS_SHIELD, E_RAW_ABS, E_RAW_REL}


def team_mode():
    m = me()
    try:
        return any(a.id != m.id and not a.summoned and (a.life or 0) > 0 and a.cell is not None for a in Fight.getAliveAllies())
    except Exception:
        return False


def sup_danger(a, foes):
    if a.cell is None:
        return 0.0
    n = 0
    for e in foes:
        if dist(e.cell.id, a.cell.id) <= (e.mp or 0) + 7:
            n += 1
    return SUP_DMG * n


def off_rate(m):
    """Our best damage per TP over the ready offensive items (kit estimate, range ignored)."""
    best = 0.0
    st = 1 + max(0, m.strength or 0) / 100.0; mg = 1 + max(0, m.magic or 0) / 100.0; sc = 1 + max(0, m.science or 0) / 100.0
    for it in items_of(m):
        if not it.offensive or it.cost <= 0 or it.cooldown_now() > 0:
            continue
        d = 0.0
        for t, a, turns, nonstack, onc in it.fx_leek:
            if onc:
                continue
            if t == E_DAMAGE:
                d += a * st
            elif t == E_POISON:
                d += 0.7 * a * max(1, turns) * mg
            elif t == E_NOVA:
                d += a * sc
        best = max(best, d / (it.cost + (0 if it.weapon else 0)))
    return best


def sup_value(it, m, a, foes, dang, side=None):
    """Life-point value of casting support item `it` on ally entity `a` (single target); side=T_ENEMY: what the
    same cast gives an enemy caught in its area."""
    side = T_ALLY if side is None else side
    wis = 1 + max(0, m.wisdom or 0) / 100.0; res = 1 + max(0, m.resistance or 0) / 100.0
    sci = 1 + max(0, m.science or 0) / 100.0
    life = a.life or 0; mx = a.maxLife or 1; missing = max(0, mx - life)
    flag = T_SUMMON if a.summoned else T_LEEK
    v = 0.0
    for e in it.effects:
        g = e[4] if e[4] is not None else 31
        if not ((g & side) and (g & flag)):
            continue
        t = e[0]; amt = ((e[1] or 0) + (e[2] or 0)) / 2.0; turns = e[3] or 0
        if t == E_HEAL:
            h = amt * wis
            if turns > 0:
                v += 0.8 * min(h * turns, missing + 0.5 * dang * turns)
            else:
                x = min(h, missing)
                if it.cooldown < 0 and x < 0.6 * h and life - dang > 0.35 * mx:
                    return 0.0               # once a fight: keep it for a real need
                v += x * (1.3 if life - dang < 0.3 * mx else 1.0)
        elif t == E_VITALITY:
            v += 0.9 * amt * wis
        elif t == E_NOVA_VIT:
            v += 0.8 * amt * sci
        elif t == E_ANTIDOTE:
            v += sum((f.value or 0) * max(1, f.turns or 1) for f in (a.effects or []) if f.type == E_POISON)
        elif t in (E_REL_SHIELD, E_RAW_REL):
            pct = amt * (res if t == E_REL_SHIELD else 1.0)
            if any(f.type == t for f in (a.effects or [])) and e[3] and not ((e[5] or 0) & 1):
                continue                     # non-stackable: already on
            v += min(0.9, pct / 100.0) * dang * max(1, turns)
        elif t in (E_ABS_SHIELD, E_RAW_ABS):
            s = amt * (res if t == E_ABS_SHIELD else 1.0)
            v += 0.8 * min(s, dang) * max(1, turns)
    if a.summoned:
        v *= 0.3
    return v


def sup_area_value(it, m, aim, ents):
    """Area support (nova vitality square): allies in the area add, enemies in it subtract."""
    v = 0.0
    for a, mine_, dang in ents:
        f = in_area(it.area, aim, a.cell.id)
        if f <= 0:
            continue
        x = sup_value(it, m, a, None, dang, T_ALLY if mine_ else T_ENEMY)
        v += f * (x if mine_ else -x)
    return v


def sup_items(m):
    out = []
    for c in (m.chips or []):
        if c is None:
            continue
        it = Item(c, False, m.id)
        if not it.types or not (it.types & SUP_TYPES) or (it.types & OFFENSIVE) or (it.types & MOVE_EFFECTS):
            continue
        if it.self_cast and it.area not in (1, 2, 13):
            continue                 # area heal on ourselves (drip): the planner's
        if not any(((e[4] if e[4] is not None else 31) & T_ALLY) for e in it.effects):
            continue
        out.append(it)
    return out


def sup_cands(m, its, foes, allies, cell, reach=None, pre=False):
    """(value, item, target cell, ally or None, move cell or None) for every support cast from `cell` (or, with
    `reach`, from the nearest reachable cell that gets the ally in range). Before the search a chip we could cast
    on ourselves is worth only what the ally gains over us (the planner would have cast it on us)."""
    out = []
    ents = [(a, True, sup_danger(a, foes)) for a in allies] + [(e, False, 0.0) for e in foes]
    my_d = sup_danger(m, foes)
    for it in its:
        if it.cost > (m.tp or 0) or it.cooldown_now() > 0:
            continue
        if it.area in (1, 2, 13):
            v_self = sup_value(it, m, m, foes, my_d, T_CASTER) if (pre and it.self_cast and it.fx_self) else 0.0
            for a, _, dang in ents[:len(allies)]:
                if a.id == m.id:
                    continue
                v = sup_value(it, m, a, foes, dang) - v_self
                if v <= 0:
                    continue
                ac = a.cell.id
                best_c = None
                for c in ([cell] + (sorted((x for x in reach if x != cell), key=lambda x: (reach[x], x)) if reach else [])):
                    g = geo(c, ac)
                    if g[0] < it.minr or g[0] > it.maxr or (c != ac and not launch_geo(it.launch, g[2], g[3])) or (it.los and not g[1]):
                        continue
                    best_c = c
                    break
                if best_c is not None:
                    out.append((v, it, ac, a, None if best_c == cell else best_c))
        else:
            aims = set([cell] + [a.cell.id for a in allies])
            for aim in aims:
                g = geo(cell, aim)
                if g[0] < it.minr or g[0] > it.maxr or (cell != aim and not launch_geo(it.launch, g[2], g[3])) or (it.los and not g[1]):
                    continue
                v = sup_area_value(it, m, aim, ents)
                if v > 0:
                    out.append((v, it, aim, None, None))
    return out


def ally_support(pre):
    """pre=True: before the search, only casts worth more per TP than our attacks (one move allowed);
    pre=False: TP left after the plan, any cast worth SUP_MIN per TP. Returns the trace."""
    if not SUPPORT or not team_mode():
        return ''
    m = me()
    if m.cell is None:
        return ''
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
    allies = [a for a in Fight.getAliveAllies() if a.cell is not None and (a.life or 0) > 0]
    its = sup_items(m)
    if not its:
        return ''
    thr = SUP_PRE * off_rate(m) if pre else SUP_MIN
    tr = ''; moved = False
    for _ in range(5):
        if over(0.3):
            break
        reach = reachable(m.cell.id, m.mp or 0) if (pre and not moved and (m.mp or 0) > 0) else None
        cands = sup_cands(m, its, foes, allies, m.cell.id, reach, pre)
        best = None
        for v, it, tgt, a, mvc in cands:
            r = v / max(1, it.cost)
            if r < thr or (mvc is not None and r < 2 * thr):
                continue
            key = r - (0.01 * reach.get(mvc, 0) if mvc is not None else 0)
            if best is None or key > best[0]:
                best = (key, v, it, tgt, a, mvc)
        if best is None:
            break
        _, v, it, tgt, a, mvc = best
        if mvc is not None:
            m.moveToward(Cell.get(mvc)); moved = True
            _GEO.clear(); _GEO_E.clear()
        try:
            if a is not None:
                if not m.canUseChip(it.obj, a):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useChip(it.obj, a)
            else:
                r = m.useChipOnCell(it.obj, tgt)
        except Exception:
            r = None
        tr += ' | %%s %%s>%%s %%.0f:%%s' %% ('pre' if pre else 'ally', it.name[:7], (a.name[:6] if a is not None else 'c%%d' %% tgt), v, r)
        if r is None or r <= 0:
            its = [x for x in its if x.id != it.id]
    if tr:
        log('V10G T%%d support%%s' %% (Fight.turn, tr))
    return tr


AIR_SWING = True
''' % sw

rep("AIR_SWING = True\n", SUPPORT_CODE)
# pre-search support: before the snapshot, so the search plans with the TP / cell left
rep("        track_burn(m); track_burn(enemy)\n",
    "        sup_pre = ''\n"
    "        if SUPPORT and not boss:\n"
    "            try:\n"
    "                sup_pre = ally_support(True)\n"
    "            except Exception as ex:\n"
    "                log('V10 support error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "            if sup_pre:\n"
    "                _GEO.clear(); _GEO_E.clear()\n"
    "                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]\n"
    "        track_burn(m); track_burn(enemy)\n")
rep("        if AIR_SWING:\n            try:\n                tr += air_swing(plan_uses(plan))\n",
    "        if SUPPORT and not boss:\n"
    "            try:\n"
    "                tr += ally_support(False)\n"
    "            except Exception as ex:\n"
    "                log('V10 support error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "        if AIR_SWING:\n            try:\n                tr += air_swing(plan_uses(plan))\n")

# ---- grapple opener
rep("            if INV_ON and E_PERMUT in it.types:\n",
    "            if GRAPPLE and E_ATTRACT in it.types:\n"
    "                # grapple: the focus (first entity in line) slides to the aimed cell between us and it\n"
    "                if B['life'] <= 0 or not can_use(it, cell, tgt, sim) or not grap_ok(cell, tgt, B['cell'], it):\n"
    "                    return None\n"
    "                sim['tp'] -= it.cost\n"
    "                sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1\n"
    "                apply_item(it, A, B, sim)\n"
    "                B['cell'] = tgt; sim['swap'] = False; sim['pull'] = True\n"
    "                continue\n"
    "            if INV_ON and E_PERMUT in it.types:\n")
rep("def run_plan(plan, A0, B0, cell0, tp0, mp0, weapon0, bulbs=None):\n",
    '''GRAPPLE = %(GRAPPLE)s         # grapple as an attack opener: pull the focus to a cell in line, then the pack on it there
GRAP_CELLS = %(GRAP_CELLS)s          # cells tried for the grapple opener


def grap_ok(c, aim, bcell, it):
    """From c, aimed at `aim`, the first entity in line is the focus on `bcell` and it slides all the way to `aim`."""
    cx_, cy_ = cxy(c); ax, ay = cxy(aim); bx, by = cxy(bcell)
    if not ((cx_ == ax == bx) or (cy_ == ay == by)):
        return False
    sx = (ax > cx_) - (ax < cx_); sy = (ay > cy_) - (ay < cy_)
    if ((bx > cx_) - (bx < cx_), (by > cy_) - (by < cy_)) != (sx, sy):
        return False
    db = abs(bx - cx_) + abs(by - cy_); da = abs(ax - cx_) + abs(ay - cy_)
    if da >= db or db > it.maxr or db < max(1, it.minr):
        return False
    if not geo(c, bcell)[1]:
        return False
    ents = set(x[0] for x in ENEMY_ENTS) | set(x[0] for x in ALLY_ENTS)
    for k in range(1, db):
        n = Field.cellFromXY(cx_ + sx * k, cy_ + sy * k)
        if n is None or n.obstacle or n.id in ents:
            return False
    return True


def run_plan(plan, A0, B0, cell0, tp0, mp0, weapon0, bulbs=None):
''' % sw)
rep("    if INV_ON and offensive:\n        # inversion first",
    '''    if GRAPPLE and offensive:
        # grapple first: from a cell in line with the focus it slides to the cell k steps from us, then the best pack
        for gp in [it for it in items if E_ATTRACT in it.types and it.current_cooldown() == 0 and it.cost < tp0][:1]:
            n_g = 0; ex_, ey_ = cxy(ecell)
            for c in sorted(reach, key=lambda x: (reach[x], x)):
                if n_g >= GRAP_CELLS or over(0.5):
                    break
                qx, qy = cxy(c)
                if not (qx == ex_ or qy == ey_):
                    continue
                db = abs(qx - ex_) + abs(qy - ey_)
                if db < 2 or db > gp.maxr:
                    continue
                sx = (ex_ > qx) - (ex_ < qx); sy = (ey_ > qy) - (ey_ < qy)
                aims = []
                for k in range(1, db):
                    n = Field.cellFromXY(qx + sx * k, qy + sy * k)
                    if n is not None:
                        aims.append(n.id)
                if not aims or not grap_ok(c, aims[0], ecell, gp):
                    continue
                n_g += 1
                for aim in aims[:4]:
                    for gi, pre in enumerate(prefixes[:2]):
                        left = tp0 - pre_costs[gi] - gp.cost
                        if left <= 0:
                            continue
                        att = pack(c, aim, offensive, left, weapon0, vals, 'ratio')
                        if att:
                            add(pre + mv(c) + [('use', gp, aim)] + at(att, aim), 'grap')
    if INV_ON and offensive:
        # inversion first''')
rep("        if groups[gi] in ('jump', 'flee', 'inv'):\n",
    "        if groups[gi] in ('jump', 'flee', 'inv', 'grap'):\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
