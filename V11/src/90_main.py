# ---- 90_main: turn loop -----------------------------------------------------
def invincible(e):
    try:
        return any(f.type == E_ADD_STATE and int(f.value or 0) == ST_INVINCIBLE for f in (e.effects or []))
    except Exception:
        return False


CHEST_W = 0          # chest hunts: a chest's focus score / this (0 = chests are ordinary enemies)


def is_chest(e):
    try:
        return type(e).__name__ == 'Chest'
    except Exception:
        return False


def main_enemy():
    best = None; bd = 9999
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned]
    if CHEST_W:
        ch = [e for e in foes if is_chest(e) and e.cell is not None and (e.life or 0) > 0]
        if ch:
            foes = ch
    vul = [e for e in foes if not invincible(e)]
    for e in (vul or foes):
        if e.summoned:
            continue
        d = me().distance(e)
        if d is not None and d < bd:
            best, bd = e, d
    return best


FFA_FOCUS = False       # free-for-all: focus the weakest enemy leek we can attack this turn, not the nearest
FFA_REACH = 10         # our MP + this many cells = "can be attacked this turn"


def ffa_focus():
    """Free-for-all (no allied leek, 2+ enemy leeks): the weakest enemy leek in reach, or None."""
    m = me()
    if m.cell is None:
        return None
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0 and not invincible(e)]
    if len(foes) < 2 or len([a for a in Fight.getAliveAllies() if not a.summoned]) > 1:
        return None
    lim = (m.mp or 0) + FFA_REACH
    best = None; bk = None
    for e in foes:
        d = dist(m.cell.id, e.cell.id)
        if d > lim:
            continue
        eff = (e.life or 0) + (e.absoluteShield or 0)
        rel = min(max(e.relativeShield or 0, 0), 80)
        if CHEST_W and is_chest(e):
            eff /= CHEST_W
        k = (int(eff / max(0.2, 1.0 - rel / 100.0)), d, e.id)
        if bk is None or k < bk:
            best, bk = e, k
    return best


TURRET_W = 1.0         # team fights with turrets: the enemy turret's focus score / this (its death ends the fight)
TUR_SUP = 2.0          # support on our own turret: x this
TUR_LATE = 9999          # from this turn the turret weight grows (draws at turn 64)
TUR_RAMP = 10          # ... by 1/this of itself per turn
TUR_WALK = False        # ... and late, with no enemy leek in reach, walk to the enemy turret
TUR_FORCE = 0         # from this turn the enemy turret is the focus at any distance (0 = off)


def turret_w():
    return TURRET_W * (1.0 + max(0, (Fight.turn or 0) - TUR_LATE) / float(TUR_RAMP))


ET = [None]


def turret_id(enemy=True):
    try:
        t = Fight.getEnemyTurret() if enemy else Fight.getAlliedTurret()
        return None if t is None else t.id
    except Exception:
        return None


BULB_FOCUS = False       # enemy attack summons can be the team focus
BULB_FOCUS_MIN = 0.8     # ... when summon_weight (their damage per turn x 3 / life) is at least this


def focus_enemy():
    """Team focus target (farmer / team fights): every one of our leeks picks the same enemy so the
    damage lands on one leek at a time. Score = effective HP (life + absolute shield, relative shield
    applied) / (1 + 0.5 x our leeks that reach it this turn) / (1 + its STR+MAG / 1000); lowest wins,
    ties by id. A leek that cannot reach the focus this turn keeps its nearest enemy. Solo fights
    (one leek on our side) are unchanged."""
    if FFA_FOCUS:
        f = ffa_focus()
        if f is not None:
            return f
    ET[0] = turret_id(True)
    near_leek = False
    if TUR_FORCE and ET[0] is not None and (Fight.turn or 0) >= TUR_FORCE:
        tf = next((e for e in Fight.getAliveEnemies() if e.id == ET[0] and e.cell is not None and (e.life or 0) > 0), None)
        if tf is not None:
            return tf
    mine = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None]
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
    vul = [e for e in foes if not invincible(e)]     # boss phases: an invincible enemy is never the focus
    if vul:
        foes = vul
    if len(mine) <= 1 or len(foes) <= 1:
        return main_enemy()
    bw = {}
    if BULB_FOCUS:
        for e in Fight.getAliveEnemies():
            try:
                if e.summoned and e.cell is not None and (e.life or 0) > 0:
                    w_ = summon_weight(e)
                    if w_ is not None and w_ >= BULB_FOCUS_MIN:
                        bw[e.id] = w_; foes.append(e)
            except Exception:
                pass
    if TUR_NEAR and ET[0] is not None:
        mr = my_reach(me())
        near_leek = any(e.id != ET[0] and dist(me().cell.id, e.cell.id) <= mr for e in foes)
    best = None; bs = None
    for e in foes:
        eff = (e.life or 0) + (e.absoluteShield or 0)
        rel = min(max(e.relativeShield or 0, 0), 80)
        eff = eff / max(0.2, 1.0 - rel / 100.0)
        reach = sum(1 for a in mine if dist(a.cell.id, e.cell.id) <= (a.maxMP or 6) + 10)
        dmg = (e.strength or 0) + (e.magic or 0)
        sc = eff / (1.0 + 0.5 * reach) / (1.0 + dmg / 1000.0)
        if e.id in bw:
            sc /= max(0.5, bw[e.id])
        if e.id == ET[0]:
            if not (TUR_NEAR and (Fight.turn or 0) < TUR_LATE and near_leek):
                sc /= turret_w()
        elif CHEST_W and is_chest(e):
            sc /= CHEST_W
        if best is None or bs is None or sc < bs - 1e-9 or (abs(sc - bs) <= 1e-9 and e.id < best.id):
            bs, best = sc, e
    m = me()
    if best is not None and dist(m.cell.id, best.cell.id) <= (m.maxMP or 6) + 12:
        return best
    if TUR_WALK and ET[0] is not None and (Fight.turn or 0) >= TUR_LATE:
        tur = next((e for e in foes if e.id == ET[0]), None)
        near = [e for e in foes if e.id != ET[0] and dist(m.cell.id, e.cell.id) <= (m.maxMP or 6) + 10]
        if tur is not None and not near:
            return tur
    return main_enemy()


def alive(e):
    return e is not None and e.cell is not None and (e.life or 0) > 0


def return_kills(it, tgt_ent):
    """Live guard: would this attack's WORST-case damage return (max roll, crit) kill us?
    Engine: return = raw damage before the target's shields x its damage return %."""
    try:
        ret = (tgt_ent.damageReturn or 0) if tgt_ent is not None else 0
    except Exception:
        ret = 0
    if ret <= 0:
        return False
    m = me()
    raw = 0.0
    for e in it.effects:
        if e[0] == E_DAMAGE and not ((e[5] or 0) & 4):
            raw += (e[2] or e[1] or 0) * (1 + max(0, m.strength or 0) / 100.0) * (1 + (m.power or 0) / 100.0) * 1.3
    return raw * ret / 100.0 >= (m.life or 0)


def execute(plan, enemy=None):
    """Run the plan; returns a compact trace of engine return codes
    (1 success, 2 critical, 0 failed, negatives = invalid). An attack is skipped
    ('x') when the enemy standing on its target cell at plan start has died, or
    when the planned enemy is dead and no living enemy stands on the cell."""
    m = me(); trace = []
    on_cell = {x.cell.id: x for x in Fight.getAliveEnemies() if x.cell is not None}
    for st in plan:
        if st[0] == 'move':
            r = m.moveToward(Cell.get(st[1]))
            trace.append('M%s' % r)
        else:
            it, tgt = st[1], st[2]
            if it.offensive and return_kills(it, on_cell.get(tgt)):
                trace.append('%s:R' % it.name[:6])      # skipped: the return would kill us
                continue
            if it.offensive:
                f = on_cell.get(tgt)
                if (f is not None and not alive(f)) or (f is None and enemy is not None and not alive(enemy)):
                    trace.append('%s:x' % it.name[:6])
                    continue
            if it.weapon:
                w = m.weapon
                if w is None or w.id != it.id:
                    m.setWeapon(it.obj)
                r = m.useWeaponOnCell(tgt)
            else:
                r = m.useChipOnCell(it.obj, tgt)
            trace.append('%s:%s' % (it.name[:6], r))
            if it.special and (r is None or r <= 0):
                trace.append('stop')
                break
    return ' '.join(trace)


def plan_uses(plan):
    used = {}
    for st in plan:
        if st[0] == 'use':
            used[st[1].id] = used.get(st[1].id, 0) + 1
    return used


FIX_RECAST = False      # leftover TP: never recast a chip made only of non-stacking lasting effects (it replaces itself)
LEFTOVER_NET = False    # leftover TP: price an attack by the damage that actually lands on the target (its live
                        # relative / absolute shields taken off, poison not shielded) and spend in value-per-TP
                        # order, skipping the items the shields would nullify (they still burn an absolute shield,
                        # so this only reorders the greedy spend, it does not stop attacking)


def leftover_net(it, ent, st, mg, memo=None):
    """damage this item lands on `ent` now: direct minus its live shields, poison in full (the engine has no
    shield term on poison). 0 for anything that is not damage. Reads the two shield fields directly (a snapshot
    walks every effect) and memoises per (item, target, shields): a hit that burns an absolute shield changes the
    key, so the value is recomputed then and only then."""
    try:
        rel = max(0.0, ent.relativeShield or 0) / 100.0
        abst = max(0.0, ent.absoluteShield or 0)
    except Exception:
        rel = 0.0; abst = 0.0
    key = (it.id, ent.id, rel, abst)
    if memo is not None and key in memo:
        return memo[key]
    v = 0.0
    for t, a, turns, nonstack, onc in it.fx:
        if onc:
            continue
        if t == E_DAMAGE:
            d = a * st
            v += max(0.0, d - d * rel - abst)
        elif t == E_POISON:
            v += 0.7 * a * max(1, turns) * mg
    if memo is not None:
        memo[key] = v
    return v


def spend_leftover(enemy, items, A=None, B=None, cx=None, used=None):
    """Leftover TP after the plan: attacks the engine says are legal from the
    final cell, then ready self chips. Returns a compact trace."""
    m = me(); trace = []
    if not alive(enemy):
        return 'enemy dead'
    _GEO.clear(); _GEO_E.clear()       # we moved: LoS between cells may have changed
    # the main enemy first, then its summons (nearest first)
    targets = [enemy] + sorted([x for x in Fight.getAliveEnemies() if x.summoned and x.cell is not None],
                               key=lambda x: me().distance(x) or 99)
    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si and not i.heals_target and not (COVID_HOLD and i.id in HOLD_IDS)], key=lambda i: -i.cost)
    try:                                 # free-for-all opening hold (FFA_HOLD_*): the leftover TP fires no more than the plan may
        if FFA_N[0] > FFA_HOLD_N and m.cell is not None:
            near_ = min([dist(m.cell.id, x.cell.id) for x in Fight.getAliveEnemies()
                         if not x.summoned and x.cell is not None] or [99])
            if (FFA_HOLD_T and Fight.turn <= FFA_HOLD_T) or (FFA_HOLD_D and near_ <= FFA_HOLD_D):
                attacks = []
    except Exception:
        pass
    if LEFTOVER_NET:
        st_ = 1 + max(0, m.strength or 0) / 100.0; mg_ = 1 + max(0, m.magic or 0) / 100.0; nm_ = {}
        attacks = sorted(attacks, key=lambda i: -(leftover_net(i, enemy, st_, mg_, nm_) / max(1, i.cost)))
    for tgt_ent in targets:
        if not alive(tgt_ent):
            continue
        ecell = tgt_ent.cell.id
        for _ in range(12):
            if not alive(tgt_ent):
                break
            done = False
            if LEFTOVER_NET:            # once per pass, not per item: the cheapest option the shields leave positive
                pos_ = min([o_.cost for o_ in attacks if leftover_net(o_, tgt_ent, st_, mg_, nm_) > 0] or [999])
            for it in attacks:
                if it.cost > m.tp:
                    continue
                if LEFTOVER_NET and pos_ <= m.tp and leftover_net(it, tgt_ent, st_, mg_, nm_) <= 0:
                    continue                # the shields nullify this one: a positive option is still affordable
                # range / launch line / LoS / self-hit first: a weapon switch costs 1 TP
                if not usable_from(m.cell.id, ecell, [it]):
                    continue
                if used is not None and used.get(it.id, 0) >= it.max_uses:
                    continue
                if return_kills(it, tgt_ent):
                    continue
                if FF and A is not None:
                    fc = ff_cost(it, A, m.cell.id, ecell)
                    if fc > 0 and fc > FF_MAX * shot_dmg(it, A, 1.0):
                        continue
                if it.weapon:
                    if (m.weapon is None or m.weapon.id != it.id):
                        if it.cost + 1 > m.tp:
                            continue
                        m.setWeapon(it.obj)
                    if m.canUseWeapon(tgt_ent):
                        r = m.useWeapon(tgt_ent)
                        if used is not None:
                            used[it.id] = used.get(it.id, 0) + 1
                        if r is not None and r > 0:
                            trace.append('+%s:%s' % (it.name[:6], r)); done = True
                            break
                elif it.cooldown_now() == 0 and m.canUseChip(it.obj, tgt_ent):   # live: the plan cast chips
                    if FIX_RECAST and it.rep_cap <= 1 and used is not None and used.get(it.id, 0) >= 1:
                        continue        # a non-stacking lasting effect (tranquilizer): a second cast only replaces it
                    r = m.useChip(it.obj, tgt_ent)
                    if FIX_RECAST and used is not None:
                        used[it.id] = used.get(it.id, 0) + 1
                    if r is not None and r > 0:
                        trace.append('+%s:%s' % (it.name[:6], r)); done = True
                        break
            if not done:
                break
    kit_wis = SELF_ORDER and any(i.types & AMP_WIS for i in items if i.self_cast)
    drip_skip = DRIP_FIRST and drip_for_allies()
    for it in (amp_first([i for i in items if i.self_cast and not i.special]) if SELF_ORDER else [i for i in items if i.self_cast and not i.special]):
        if SUMMONS and not it.fx_self:
            continue                    # lands on summons only
        if drip_skip and area_heal(it):
            continue                    # DRIP_FIRST: the support step aims it at the allies
        if kit_wis and E_VITALITY in it.types and Fight.turn < SELF_VIT_BY:
            try:
                if not any(f.type in AMP_WIS for f in (m.effects or [])):
                    continue            # wait for a turn with the wisdom buff on: it doubles the life gained
            except Exception:
                pass
        if A is not None and not useful_now(it, A, B, cx, leftover=True, cell=m.cell.id):
            continue
        if it.cost <= m.tp and it.cooldown_now() == 0:
            if CHIP_AIM and not it.weapon and not aim_ok(it, m.cell.id):
                continue
            r = m.useChipOnCell(it.obj, support_aim(it, m.cell.id)[0] if CHIP_AIM else m.cell.id) if not it.weapon else None
            if r is not None and r > 0:
                trace.append('+%s:%s' % (it.name[:6], r))
    if SWORD_AIR and B is not None and air_useful(B, cx, m.cell.id):
        # the TP still left: swings at an empty cell next to us (stacking shield on the caster)
        for it in air_items(items):
            n = used.get(it.id, 0) if used is not None else 0
            while n < it.max_uses:
                held = m.weapon
                sw = 0 if (held is not None and held.id == it.id) else 1
                if it.cost + sw > m.tp:
                    break
                tgt = air_cell(m.cell.id)
                if tgt is None:
                    break
                if sw:
                    m.setWeapon(it.obj)
                r = m.useWeaponOnCell(tgt)
                if r is None or r <= 0:
                    break
                n += 1; trace.append('+%s~:%s' % (it.name[:6], r))
    return ' '.join(trace)


def err_where(ex):
    """' @ function:line' of the innermost frame of an exception (no import: the traceback object itself)."""
    try:
        tb = ex.__traceback__
        while tb.tb_next is not None:
            tb = tb.tb_next
        return ' @ %s:%d' % (tb.tb_frame.f_code.co_name, tb.tb_lineno)
    except Exception:
        return ''


def fallback(enemy):
    m = me()
    try:
        m.moveToward(enemy)
        ws = m.weapons or []
        if ws and (m.weapon is None or m.weapon.id != ws[0].id):
            m.setWeapon(ws[0])
        for _ in range(4):
            if not alive(enemy):
                break
            r = m.useWeapon(enemy)
            if r is None or r <= 0:
                break
    except Exception as ex:
        log('V10 fallback error ' + type(ex).__name__ + ': ' + str(ex)[:200])


LAST_LIVES = (-1, -1)      # (our life, enemy life) at our previous turn; -1 = none yet
PASSIVE = False       # 1 v 1: an enemy parked on one cell through a standoff is planned with 0 MP
PASSIVE_N = 3       # ... after this many of our turns in a row on the same cell with nobody losing HP
PASSIVE_WD = {}     # walking distance from the passive enemy's cell (PASS_PULL), this turn
EXCH_PASS_OFF = False
PASS_PULL = 0
INERT_N = 3
FIRE_PULL = 0     # pull toward the nearest firing cell (walking steps), plans that deal nothing
FIRE_IDLE = 8       # ... also for a moving enemy after this many idle turns
FIRE_WD = {}        # walking steps to the nearest cell we can fire on the enemy from, this turn
FIRE_SAFE = False     # the pull stops one walk (our MP) short of the firing cells until the enemy is shown harmless
FIRE_FULLMP = False  # ... and the reply is planned with its full MP until then
FIRE_LATE = 12      # ... or until this many idle turns (a draw is close: take the risk)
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
