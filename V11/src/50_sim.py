# ---- 50_sim: geometry + applying a plan to a state copy -------------------
_XY = {}
_GEO = {}      # (from, to) -> (dist, los, line, diag); cleared every turn (LoS depends on entities)
_PL = {}       # (from, to) -> Field.pathLength; cleared every turn (entities block paths)


def cxy(c):
    xy = _XY.get(c)
    if xy is None:
        cell = Cell.get(c) if c is not None else None
        if cell is None:
            return (999, 999)      # no such cell (a dead / removed entity's position): out of every reach, not cached
        xy = (cell.x, cell.y)
        _XY[c] = xy
    return xy


def dist(a, b):
    """Cell distance = Manhattan distance on the cell coordinates (checked
    against Field.cellDistance on 4144 pairs)."""
    p = _XY.get(a) or cxy(a); q = _XY.get(b) or cxy(b)
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


_EV = [None]    # enemy view: id of the entity whose body LoS ignores (REPLY_LOS: an enemy that walks to its
                # firing cell has left its old cell; the default LoS only ignores OUR cell)
_EV_OK = [True]
_GEO_E = {}     # geo() in the enemy view; cleared every turn


def geo_e(a, b):
    g = _GEO_E.get((a, b))
    if g is None:
        p = _XY.get(a) or cxy(a); q = _XY.get(b) or cxy(b)
        dx, dy = abs(p[0] - q[0]), abs(p[1] - q[1])
        los = None
        if a == b:
            los = True
        elif _EV_OK[0]:
            try:
                los = bool(Field.lineOfSight(a, b, [_EV[0]]))
            except Exception as ex:
                _EV_OK[0] = False
                log('V10 LoS ignore list unsupported: ' + str(ex)[:120])
        if los is None:
            los = bool(Field.lineOfSight(a, b))
        g = (dx + dy, los, dx == 0 or dy == 0, dx == dy)
        _GEO_E[(a, b)] = g
    return g


def geo_ev(a, b):
    """geo() with the enemy view (REPLY_LOS builds only: 60_search rebinds `geo` to this)."""
    if _EV[0] is not None:
        return geo_e(a, b)
    return geo_plain(a, b)


def geo(a, b):
    g = _GEO.get((a, b))
    if g is None:
        p = _XY.get(a) or cxy(a); q = _XY.get(b) or cxy(b)
        dx, dy = abs(p[0] - q[0]), abs(p[1] - q[1])
        g = (dx + dy, a == b or bool(Field.lineOfSight(a, b)), dx == 0 or dy == 0, dx == dy)
        _GEO[(a, b)] = g
    return g


geo_plain = geo     # the hot path stays free of the enemy-view test unless REPLY_LOS is on


# engine launch types: 1 line, 2 diagonal, 3 line or diagonal, 4 neither, 5 not diagonal, 6 not line, 7 any
_LAUNCH = {1: lambda l, d: l, 2: lambda l, d: d, 3: lambda l, d: l or d, 4: lambda l, d: not (l or d),
           5: lambda l, d: not d, 6: lambda l, d: not l}


def launch_geo(lt, line, diag):
    f = _LAUNCH.get(lt)
    return True if f is None else f(line, diag)


def path_len(a, b):
    pl = _PL.get((a, b))
    if pl is None:
        pl = _PL[(a, b)] = Field.pathLength(a, b)
    return pl


def reachable(start, mp, free=None):
    """BFS over walkable empty cells: {cell: steps} within mp steps. `free`: a cell counted as empty although an
    entity stands on it now (REPLY_VACATE: the cell we leave during our turn)."""
    seen = {start: 0}
    frontier = [start]
    for step in range(1, mp + 1):
        nxt = []
        for c in frontier:
            x, y = cxy(c)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = Field.cellFromXY(x + dx, y + dy)
                if n is None:
                    continue
                nid = n.id
                if nid in seen or n.obstacle or (not n.empty and nid != free):
                    continue
                seen[nid] = step
                nxt.append(nid)
        frontier = nxt
        if not frontier:
            break
    return seen


def can_use(it, frm, tgt, sim):
    """Range / launch / LoS / TP / uses / cooldown check for using `it` from
    cell `frm` on cell `tgt` in sim state `sim`."""
    cost = it.cost + (1 if it.weapon and sim['weapon'] != it.id else 0)
    if cost > sim['tp']:
        return False
    if sim['uses'].get(it.id, 0) >= it.max_uses:
        return False
    if not it.weapon and (it.current_cooldown() > 0 or (it.cooldown > 0 and sim['uses'].get(it.id, 0) > 0)):
        return False
    d, los, line, diag = geo(frm, tgt)
    if d < it.minr or d > it.maxr:
        return False
    if frm != tgt and not launch_geo(it.launch, line, diag):
        return False
    if it.los and not los:
        return False
    return True


def in_area(area, t, c):
    """Power factor of cell `c` in the area of an item aimed at `t` (engine:
    1 - 0.2 x distance to the aimed cell), 0 when `c` is outside the area.
    Laser lines and special areas count as single-cell here."""
    tx, ty = cxy(t); qx, qy = cxy(c)
    dx = abs(tx - qx); dy = abs(ty - qy); m = dx + dy
    if area in (3, 4, 5):
        ok = m <= area - 2
    elif area in (6, 7):
        ok = (dx == 0 or dy == 0) and m <= area - 4
    elif area in (8, 9, 10):
        ok = dx == dy and dx <= area - 7
    elif area in (11, 12):
        ok = max(dx, dy) <= area - 10
    else:
        ok = m == 0
    return max(0.0, 1.0 - 0.2 * m) if ok else 0.0


_AIMS = {}     # cell -> [(aim cell, distance)] within 2 cells, walls excluded (static per fight)


def aim_cells(c):
    """Cells an area item could be aimed at to catch `c` (distance 1-3 - circle 3
    / plus 3 / X 3 areas reach 3 cells -, nearest first, obstacles excluded)."""
    r = _AIMS.get(c)
    if r is None:
        x, y = cxy(c); r = []
        for dx in (-3, -2, -1, 0, 1, 2, 3):
            for dy in (-3, -2, -1, 0, 1, 2, 3):
                m = abs(dx) + abs(dy)
                if m == 0 or m > 3:
                    continue
                n = Field.cellFromXY(x + dx, y + dy)
                if n is None or n.obstacle:
                    continue
                _XY[n.id] = (x + dx, y + dy)
                r.append((n.id, m))
        r.sort(key=lambda p: p[1])
        _AIMS[c] = r
    return r


_SPL = {}      # (target, (owner, item id)s) -> [(aim cell, x, y, items catching target, their max range, ids, factor by area)]


def splash_aims(target, items):
    """Aim cells around `target` and the items whose area catches it from there: independent
    of the caster's cell, so computed once per (target, items) per turn (cleared every turn)."""
    k = (target, tuple((it.owner, it.id) for it in items))    # owner: our items and theirs can share ids
    r = _SPL.get(k)
    if r is None:
        r = []
        for t, m in aim_cells(target):
            its = [it for it in items if in_area(it.area, t, target) > 0]
            if its:
                tx, ty = cxy(t)
                r.append((t, tx, ty, its, max(it.maxr for it in its), tuple(i.id for i in its),
                          {it.area: in_area(it.area, t, target) for it in its}))
        _SPL[k] = r
    return r


def splash_pack(frm, target, items, tp, weapon, vals, key, tag):
    """Best area attack on `target` aimed at a nearby cell from `frm` (used when
    no direct shot exists): (aim cell, factor, items) or None."""
    fx, fy = _XY.get(frm) or cxy(frm)
    for t, tx, ty, its, maxr, ids, fac in splash_aims(target, items):
        if abs(fx - tx) + abs(fy - ty) > maxr:      # dist(frm, t), inlined (hottest loop)
            continue
        att = pack(frm, t, its, tp, weapon, vals, key, tag=(tag, ids))
        if att:
            return t, fac[att[0].area], att
    return None


FF = False              # area shots: damage on our own entities counts against the plan
FF_W = 1.0            # ... x this
FF_BULB = 0.3         # ... allied summons x this
FF_MAX = 0.5          # ... plan dropped when the ally cost of one shot passes this x its damage on the enemy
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


FF_HEAL = False        # friendly-fire cost of a healing weapon = its damage minus its heal on the ally (mk_blaser)


def shot_heal(it, A, f):
    cur = A['cur']; wis = 1 + max(0, cur.get('wisdom', 0) or 0) / 100.0
    g = 0.0
    for e in it.effects:
        if e[0] == E_HEAL and ((e[4] if e[4] is not None else 31) & T_ALLY):
            g += ((e[1] or 0) + (e[2] or 0)) / 2.0 * wis
    return g * f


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
        tot += w * (max(0.0, shot_dmg(it, A, f) - shot_heal(it, A, f)) if FF_HEAL else shot_dmg(it, A, f))
    return FF_W * tot


def self_hit(it, frm, tgt):
    """The item's area, aimed at `tgt`, would catch its caster standing on `frm`."""
    return it.splash and in_area(it.area, tgt, frm) > 0


def self_splash(it, A, f):
    """Our own area catching us (devil strike: range 0, its circle centred on our cell; a blast aimed too close): each
    damage effect whose target flags include the caster hits us through our own shields, the absolute shield taken off
    every hit (a helmet up makes the 5 x 25 strike nearly free); poison on us is queued. Applied to A, returns the
    life it costs. Before 2026-12-01 any such plan was dropped, so devil strike was never cast."""
    cur = A['cur']; pw = 1 + A['power'] / 100.0; tot = 0.0
    for t, a, turns, nonstack, on_caster in it.fx_self:
        if on_caster:
            continue
        if t == E_DAMAGE:
            raw = a * f * (1 + max(0, cur['strength']) / 100.0) * pw
            tot += max(0.0, raw - raw * A['rel'] / 100.0 - A['abs'])
        elif t == E_POISON:
            p = a * f * (1 + max(0, cur['magic']) / 100.0) * pw
            A['pf'] += p * max(1, turns)
    tot = min(tot, max(0.0, A['life']))
    A['life'] -= tot
    return tot


BULB_W = 0.5    # damage to a summon counts half as "damage dealt" (a kill also lowers their summon count)


GRAPPLE = False         # grapple as an attack opener: pull the focus to a cell in line, then the pack on it there
GRAP_CELLS = 8          # cells tried for the grapple opener


def push_land(c, aim, bcell):
    """Engine Map.getPushLastAvailableCell: from c, aimed at `aim` beyond the focus on `bcell` (same line, focus the
    first entity in it), the focus slides away from us toward `aim` and stops before the first obstacle / entity.
    Returns its landing cell, or None when the push does not apply or moves nothing."""
    cx_, cy_ = cxy(c); ax, ay = cxy(aim); bx, by = cxy(bcell)
    if not ((cx_ == ax == bx) or (cy_ == ay == by)):
        return None
    sx = (bx > cx_) - (bx < cx_); sy = (by > cy_) - (by < cy_)
    if (sx, sy) == (0, 0) or ((ax > bx) - (ax < bx), (ay > by) - (ay < by)) != (sx, sy):
        return None
    k = 1
    while (cx_ + sx * k, cy_ + sy * k) != (bx, by):          # the focus must be the first entity in line
        n = Field.cellFromXY(cx_ + sx * k, cy_ + sy * k)
        if n is None or n.obstacle or not n.empty:
            return None
        k += 1
    land = bcell; x, y = bx, by
    while (x, y) != (ax, ay):
        n = Field.cellFromXY(x + sx, y + sy)
        if n is None or n.obstacle or not n.empty:
            break
        x, y = x + sx, y + sy; land = n.id
    return None if land == bcell else land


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
    """Apply plan steps to copies. Returns (A, B, end_cell, dealt) or None if
    any step is illegal."""
    A = copy_side(A0); B = copy_side(B0)
    sim = {'tp': tp0, 'mp': mp0, 'weapon': weapon0, 'uses': {}}
    cell = cell0; dealt = 0.0; hit = {}
    for st in plan:
        if st[0] == 'move':
            if st[1] == cell:
                continue
            pl = path_len(cell, st[1])
            if pl is None or pl < 0 or pl > sim['mp']:
                return None
            sim['mp'] -= pl; cell = st[1]
        else:
            it, tgt = st[1], st[2]
            if GRAPPLE and E_ATTRACT in it.types:
                # grapple: the focus (first entity in line) slides to the aimed cell between us and it
                if B['life'] <= 0 or not can_use(it, cell, tgt, sim) or not grap_ok(cell, tgt, B['cell'], it):
                    return None
                sim['tp'] -= it.cost
                sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1
                apply_item(it, A, B, sim)
                B['cell'] = tgt; sim['swap'] = False; sim['pull'] = True
                continue
            if E_PUSH in it.types:
                # push (boxing glove): the focus, first in line, slides away from us toward the aimed cell
                if B['life'] <= 0 or not can_use(it, cell, tgt, sim):
                    return None
                land = push_land(cell, tgt, B['cell'])
                if land is None:
                    return None
                sim['tp'] -= it.cost
                sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1
                apply_item(it, A, B, sim)
                B['cell'] = land; sim['swap'] = False; sim['pull'] = True
                continue
            if INV_ON and E_PERMUT in it.types:
                # inversion: the caster and the enemy leek on the target cell swap cells; its enemy-flagged
                # effects (20% vulnerability, 1 turn) land on it
                if tgt != B['cell'] or B['life'] <= 0 or not can_use(it, cell, tgt, sim):
                    return None
                sim['tp'] -= it.cost
                sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1
                apply_item(it, A, B, sim)
                B['cell'] = cell; cell = tgt; sim['swap'] = True
                continue
            if not can_use(it, cell, tgt, sim):
                return None
            if it.weapon and sim['weapon'] != it.id:
                sim['tp'] -= 1; sim['weapon'] = it.id
            sim['tp'] -= it.cost
            sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1
            if tgt == B['cell'] and it.offensive:
                if B['life'] <= 0:
                    continue               # enemy already dead: execution skips the shot
                if it.harms and self_hit(it, cell, tgt):
                    dealt -= self_splash(it, A, in_area(it.area, tgt, cell))
                    if A['life'] <= 0:
                        return None
                b0 = B['life']
                d_ = apply_item(it, A, B, sim)
                fc = ff_cost(it, A, cell, tgt) if FF else 0.0
                if fc > 0 and fc > FF_MAX * max(1.0, d_) and B['life'] > 0:
                    return None            # more harm to our side than to theirs
                dealt += d_ - fc
                if A['life'] <= 0 and B['life'] > 0:
                    return None            # damage return would kill us on our own turn
            elif bulbs and tgt in bulbs and it.offensive:
                if it.harms and self_hit(it, cell, tgt):
                    dealt -= self_splash(it, A, in_area(it.area, tgt, cell))
                    if A['life'] <= 0:
                        return None
                bs = hit.get(tgt)
                if bs is None:
                    bs = copy_side(bulbs[tgt]); hit[tgt] = bs
                if bs['life'] <= 0:
                    return None            # already dead: the shot would be wasted
                before = bs['life']
                apply_item(it, A, bs, sim)
                wb = bs.get('w')
                if wb is not None and wb <= 0:
                    return None            # SUMMON_W: an inert summon (plant) is not a target
                dealt += (BULB_W if wb is None else wb) * (before - bs['life'])
                if bs['life'] <= 0:
                    B['summons'] = max(0, B['summons'] - 1)
            elif it.offensive and it.splash:
                # aimed next to the enemy: the area catches it at reduced power
                f = in_area(it.area, tgt, B['cell'])
                if f <= 0:
                    return None
                if it.harms and self_hit(it, cell, tgt):
                    dealt -= self_splash(it, A, in_area(it.area, tgt, cell))
                    if A['life'] <= 0:
                        return None
                d_ = apply_item(it, A, B, sim, f)
                fc = ff_cost(it, A, cell, tgt) if FF else 0.0
                if fc > 0 and fc > FF_MAX * max(1.0, d_) and B['life'] > 0:
                    return None
                dealt += d_ - fc
                if A['life'] <= 0 and B['life'] > 0:
                    return None
            elif E_TELEPORT in it.types:
                # jump / teleportation (JUMP_REACH plans): the caster lands on a free walkable cell; no MP spent.
                # Tested after the attack branches so that shots do not pay for it (operation budget)
                n = Cell.get(tgt)
                if tgt == cell or n is None or n.obstacle or not n.empty:
                    return None
                cell = tgt
            else:
                apply_item(it, A, A, sim)
    A['cell'] = cell
    A['used'] = frozenset(sim['uses'])      # readiness at our next turn (value model v2)
    return A, B, cell, dealt, sim


