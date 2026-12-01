# ---- AI tournament: summons (bulbs, corn) and the summon-only buffs, played with the TP the plan leaves
SUMMONS = False        # summons + summon-only effects (tournament base delta)
SUM_PRE = False          # attack bulbs cast before the plan when ready (round 5: lightning bulb)
SUM_PRE_D = 14          # ... with an enemy leek within this many cells
SUM_PRE_CHIPS = ('lightning_bulb',)
BULB_COLLAR = True      # collar (WIS) on our bulbs: only for healing bulbs
SUMMON_BASE = ('fire_bulb', 'iced_bulb', 'rocky_bulb')
# healing summons (round 2 of week 2 = tournament 14, free-for-all: healer_bulb 14 TP cd 7 is the kit's only lasting heal;
# its bandage / cure / drip / vaccine heal ~150-190 a turn at level 177): summoned before the plan whenever ready, on
# the free cell farthest from the enemy leeks; heal_bulb_ai heals our leek and keeps within heal range of it
HEAL_SUMMONS = ('healer_bulb',)
SUMMON_CHIPS = SUMMON_BASE + (SUM_PRE_CHIPS if SUM_PRE else ())        # corn left out: a plant next to us walled us in on tight maps
# chilli_pepper (round 13 kit, 10 TP, cd 8): a rooted 650-life summon (piquant 1-3 no LoS, capsaicin = blast around
# itself + poison). Round 13 night 1 (2,043 fights): no pepper ever acted, yet sides that cast one scored higher at equal
# strength and fight length (strong, 12-30 turns: 0.89 vs 0.83; 31-63: 0.75 vs 0.62); strong farmers cast it on turns
# 1-2. PEPPER: summoned before the plan on turns <= PEP_TURNS, later with the TP the plan leaves; pepper_ai fires.
PEPPER = False
PEP_TURNS = 2
PEP_NEAR = 0           # ... and before the plan whenever an enemy leek is within this many cells (0 = off): our pepper plays
                       # right after us, before the enemy moves, so one dropped next to it fires (its AI runs on the server)


def _atk_chips(m):
    out = []
    for c in sorted(m.chips or [], key=lambda c: -(c.cost or 0)):
        try:
            if any(f.type in (1, 13) for f in (c.features or [])):
                out.append(c)
        except Exception:
            pass
    return out


def bulb_ai():
    """Attack bulbs: the dearest usable chips on the enemy leek; walks one step at a time until one can fire."""
    try:
        m = me()
        if m.cell is None:
            return
        foes = [e for e in Fight.getAliveEnemies() if e.cell is not None and (e.life or 0) > 0]
        if not foes:
            return
        mains = [e for e in foes if not e.summoned] or foes
        tgt = min(mains, key=lambda e: dist(m.cell.id, e.cell.id))
        atk = _atk_chips(m)

        def can(ch):
            try:
                return ((ch.currentCooldown or 0) == 0 and (me().tp or 0) >= (ch.cost or 0)
                        and bool(me().canUseChip(ch, tgt)))
            except Exception:
                return False

        def shoot():
            fired = False
            for ch in atk:
                for _ in range(3):
                    if not alive(tgt) or not can(ch):
                        break
                    try:
                        if not ok(me().useChip(ch, tgt)):
                            break
                    except Exception:
                        break
                    fired = True
            return fired

        fired = shoot()
        if not fired and alive(tgt):
            for _ in range(8):
                if (me().mp or 0) <= 0 or any(can(ch) for ch in atk):
                    break
                try:
                    if not ok(me().moveToward(tgt.cell, 1)):
                        break
                except Exception:
                    break
            fired = shoot()
            if not fired and alive(tgt) and (me().mp or 0) > 0 and dist(me().cell.id, tgt.cell.id) <= 2:
                try:                      # too close for its chips: step back and try again
                    me().moveAwayFromEntities([tgt])
                    shoot()
                except Exception:
                    pass
        for ch in (m.chips or []):        # what is left: its own shield / buff on itself
            try:
                if ch in atk or (ch.currentCooldown or 0) > 0 or (me().tp or 0) < (ch.cost or 0):
                    continue
                if me().canUseChip(ch, me()):
                    me().useChip(ch, me())
            except Exception:
                pass
    except Exception as ex:
        try:
            log('V10 bulb error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        except Exception:
            pass


def _heal_chips(m):
    out = []
    for c in (m.chips or []):
        try:
            ty = [f.type for f in (c.features or [])]
            if 2 in ty and 1 not in ty and 13 not in ty:
                out.append(c)
        except Exception:
            pass
    return out


def heal_bulb_ai():
    """Healing bulbs: heal our leek (the summoner; the most hurt non-summon ally) - heal over time whenever ready, the
    others while it misses life, dearest first; walks to stay within 4 cells of it on the cell farthest from the enemy
    leeks; what is left heals the bulb itself."""
    try:
        m = me()
        if m.cell is None:
            return
        heals = sorted(_heal_chips(m), key=lambda c: -(c.cost or 0))
        owners = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None and (a.life or 0) > 0]
        foes = [e for e in Fight.getAliveEnemies() if e.cell is not None and (e.life or 0) > 0 and not e.summoned]

        def cast_on(t, need):
            for ch in heals:
                hot = any((f.turns or 0) > 0 for f in (ch.features or []))
                for _ in range(3):
                    try:
                        if (ch.currentCooldown or 0) > 0 or (me().tp or 0) < (ch.cost or 99):
                            break
                        if not hot and ((t.maxLife or 1) - (t.life or 0)) < need:
                            break
                        if not me().canUseChip(ch, t) or not ok(me().useChip(ch, t)):
                            break
                    except Exception:
                        break

        if owners:
            o = min(owners, key=lambda a: (a.life or 0) / max(1, a.maxLife or 1))
            if dist(m.cell.id, o.cell.id) > 4 and (me().mp or 0) > 0:
                try:
                    me().moveToward(o.cell, max(0, min(me().mp or 0, dist(m.cell.id, o.cell.id) - 3)))
                except Exception:
                    pass
            cast_on(o, 40)
            if (me().mp or 0) > 0:          # the cell within 4 of our leek farthest from every enemy leek
                rc = reachable(me().cell.id, me().mp or 0)
                best = None
                for c, st in rc.items():
                    if dist(c, o.cell.id) > 4 or c == o.cell.id:
                        continue
                    k = min([dist(c, e.cell.id) for e in foes] or [99])
                    if best is None or k > best[0]:
                        best = (k, c)
                if best is not None and best[1] != me().cell.id:
                    try:
                        me().moveToward(Cell.get(best[1]))
                    except Exception:
                        pass
            cast_on(o, 40)
        cast_on(me(), 60)
    except Exception as ex:
        try:
            log('V10 heal bulb error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        except Exception:
            pass


def pepper_ai():
    """chilli_pepper turn (rooted): capsaicin (blast around itself) with an enemy leek within 3, then piquant (1-3,
    no line of sight) on the nearest enemy, leeks before summons, while TP lasts."""
    try:
        m = me()
        if m.cell is None:
            return
        foes = [e for e in Fight.getAliveEnemies() if e.cell is not None and (e.life or 0) > 0]
        if not foes:
            return
        chips = my_chips()
        cap = chips.get('capsaicin'); piq = chips.get('piquant')
        near = [e for e in foes if dist(m.cell.id, e.cell.id) <= 3]
        if cap is not None and any(not e.summoned for e in near):
            try:
                if (cap.currentCooldown or 0) == 0 and (me().tp or 0) >= (cap.cost or 99) and me().canUseChip(cap, me()):
                    me().useChip(cap, me())
            except Exception:
                pass
        if piq is not None:
            for _ in range(4):
                near = sorted([e for e in Fight.getAliveEnemies() if e.cell is not None and (e.life or 0) > 0
                               and 1 <= dist(me().cell.id, e.cell.id) <= 3], key=lambda e: (bool(e.summoned), e.life or 0))
                if not near or (me().tp or 0) < (piq.cost or 99):
                    break
                try:
                    if not me().canUseChip(piq, near[0]) or not ok(me().useChip(piq, near[0])):
                        break
                except Exception:
                    break
    except Exception as ex:
        try:
            log('V10 pepper error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        except Exception:
            pass


def summon_phase(enemy, only=None):
    """Summon what is ready (attack bulbs: the free cell nearest the enemy; healing bulbs: the one farthest from every
    enemy leek), then the summon-only buffs on our best attack bulb."""
    m = me(); trace = []
    if m.cell is None or enemy is None or not alive(enemy) or enemy.cell is None:
        return ''
    chips = my_chips(); ec = enemy.cell.id
    fcells = [e.cell.id for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0] or [ec]
    for n in (only if only is not None else SUMMON_CHIPS + HEAL_SUMMONS):
        ch = chips.get(n)
        if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):
            continue
        lo, hi = (ch.minRange or 1), (ch.maxRange or 2)
        x, y = cxy(m.cell.id); cand = []
        for dx in range(-hi, hi + 1):
            for dy in range(-hi + abs(dx), hi - abs(dx) + 1):
                d = abs(dx) + abs(dy)
                if d < lo or d > hi:
                    continue
                c = cell_at(x + dx, y + dy)
                if c is None or c.obstacle or not c.empty:
                    continue
                cand.append((-min(dist(c.id, f) for f in fcells) if n in HEAL_SUMMONS else dist(c.id, ec), c.id, c))
        cand.sort(key=lambda t: (t[0], t[1]))
        fn = plant_ai if n == 'corn' else pepper_ai if n == 'chilli_pepper' else heal_bulb_ai if n in HEAL_SUMMONS else bulb_ai
        for _, _, c in cand[:14]:
            try:
                if not m.canUseChipOnCell(ch, c):
                    continue
                r = m.summon(ch, c, fn)
            except Exception as ex:
                trace.append('%s err %s' % (n, str(ex)[:60])); break
            if ok(r):
                trace.append('%s@%d' % (n, c.id)); break
    bulbs = []
    for a in Fight.getAliveAllies():
        try:
            if a.summoned and a.id != m.id and a.cell is not None and (a.life or 0) > 0 and (a.mp or 0) > 0:
                bulbs.append(a)
        except Exception:
            pass
    if bulbs:
        b = max(bulbs, key=lambda a: (a.strength or 0, a.life or 0))
        far = dist(b.cell.id, ec) > 9
        for n in (('acceleration', 'ferocity', 'whip', 'collar') if far else ('ferocity', 'whip', 'collar', 'acceleration')):
            ch = chips.get(n)
            if n == 'collar' and not BULB_COLLAR:
                continue
            if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):
                continue
            try:
                if m.canUseChip(ch, b) and ok(m.useChip(ch, b)):
                    trace.append('%s>%s' % (n[:5], (b.name or '?')[:5]))
            except Exception as ex:
                trace.append('%s err %s' % (n, str(ex)[:60]))
    return ' '.join(trace)


def summon_pre(enemy):
    """SUM_PRE: an attack bulb that is ready is summoned before the plan (it costs most of our TP)."""
    pep = PEPPER and (Fight.turn <= PEP_TURNS or (PEP_NEAR > 0 and enemy is not None and enemy.cell is not None
                                                  and me().cell is not None and dist(me().cell.id, enemy.cell.id) <= PEP_NEAR))
    if enemy is None:
        return ''
    try:
        m = me(); chips = my_chips()
        hs = [n for n in HEAL_SUMMONS if SUMMONS and chips.get(n) is not None and (chips[n].currentCooldown or 0) == 0
              and (chips[n].cost or 99) <= (m.tp or 0)]
        if hs and m.cell is not None:
            s = summon_phase(enemy, only=hs)
            if s:
                return ' | presum: ' + s
        if not (SUM_PRE or pep):
            return ''
        pre = (SUM_PRE_CHIPS if SUM_PRE else ()) + (('chilli_pepper',) if pep else ())
        ready = [n for n in pre if chips.get(n) is not None and (chips[n].currentCooldown or 0) == 0
                 and (chips[n].cost or 99) <= (m.tp or 0)]
        if not ready or m.cell is None:
            return ''
        foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
        if not foes or (ready != ['chilli_pepper'] and min(dist(m.cell.id, e.cell.id) for e in foes) > SUM_PRE_D):
            return ''
        s = summon_phase(enemy)
        return (' | presum: ' + s) if s else ''
    except Exception as ex:
        log('V10 summon error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return ''


def bulb_care():
    """TP left after the plan: the ally-only chips our kit cannot cast on itself (rampart: relative shield, loam:
    vitality; min range >= 1) on our healing bulb - it keeps healing us only while it lives. The free-for-all winners
    of tournament 14 warm-up 1 cast rampart 0.6 / loam 0.5 per 10 turns; ally support is off without a leek ally."""
    m = me(); out = []
    try:
        if m.cell is None:
            return ''
        bl = [a for a in Fight.getAliveAllies() if a.summoned and a.id != m.id and a.cell is not None and (a.life or 0) > 0
              and any(n in HEAL_SUMMONS for n in [getattr(a, 'name', '') or ''])]
        if not bl:
            bl = [a for a in Fight.getAliveAllies() if a.summoned and a.id != m.id and a.cell is not None and (a.life or 0) > 0
                  and _heal_chips(a)]
        if not bl:
            return ''
        b = min(bl, key=lambda a: (a.life or 0) / max(1, a.maxLife or 1))
        for c in (m.chips or []):
            try:
                it = Item(c, False, m.id)
            except Exception:
                continue
            if (c.minRange or 0) < 1 or not it.types or (it.types & OFFENSIVE) or (it.types & MOVE_EFFECTS):
                continue
            if not (it.types & {E_REL_SHIELD, E_VITALITY}):
                continue
            if (c.currentCooldown or 0) > 0 or (m.tp or 0) < (c.cost or 99):
                continue
            if E_VITALITY in it.types and not (it.types & {E_REL_SHIELD}) and (b.life or 0) >= 0.8 * (b.maxLife or 1):
                continue
            try:
                if m.canUseChip(c, b) and ok(m.useChip(c, b)):
                    out.append('%s>bulb' % (c.name or '?')[:6])
            except Exception:
                pass
    except Exception as ex:
        log('V10 bulb care error ' + type(ex).__name__ + ': ' + str(ex)[:120])
    return ' '.join(out)


def summon_try(enemy):
    try:
        s = summon_phase(enemy)
        c = bulb_care()
        s = (s + ' ' + c).strip()
        return (' | sum: ' + s) if s else ''
    except Exception as ex:
        log('V10 summon error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return ''


def multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n):
    """With operations left after the focus search: the same search on the other enemy leeks we can attack this turn
    (nearest first). A target replaces the focus when its best plan deals damage and gains more over that target's
    best do-nothing plan than the focus plan does over its own. Returns (best, n, enemy entity, B, others, note)."""
    global LAST_CX
    cx0 = LAST_CX
    try:
        return _multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n)
    except Exception as ex:
        OPS_BASE[0] = 0
        LAST_CX = cx0
        for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
            c.clear()
        log('V10 multi error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return best, n, enemy, B, others, ''


def _multi_target(A, B, enemy, theirs, others, bulbs, m, wid, best, n):
    global LAST_CX
    cx0 = LAST_CX
    if cx0 is None or best[1] is None or ops() + MT_COST > OPS_STOP:
        return best, n, enemy, B, others, ''
    g0 = (best[0] - cx0.best_idle) if (best[2] and best[2][0] > 0 and cx0.best_idle > -9.0) else 0.0
    offensive = [it for it in A['items'] if it.offensive and not it.special and it.current_cooldown() == 0 and not it.is_si]
    if not offensive:
        return best, n, enemy, B, others, ''
    maxr = max(it.maxr for it in offensive)
    reach = reachable(A['cell'], m.mp)
    cands = []
    for O in others:
        oc = O['cell']; d = dist(A['cell'], oc)
        if d > m.mp + maxr or O.get('invincible'):
            continue
        for c in reach:
            if dist(c, oc) <= maxr and usable_from(c, oc, offensive):
                cands.append((d, O['id'], O))
                break
    if not cands:
        return best, n, enemy, B, others, ''
    cands.sort(key=lambda x: (x[0], x[1]))
    ents = {x.id: x for x in theirs}
    chosen = (g0, best, n, enemy, B, others, cx0); tried = 0
    for d, oid, O in cands[:MULTI_TARGET]:
        if ops() + MT_COST > OPS_STOP or oid not in ents:
            break
        for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
            c.clear()
        oth = [B] + [X for X in others if X['id'] != oid]
        OPS_BASE[0] = ops()
        try:
            b2, n2 = choose_plan(A, O, A['cell'], m.tp, m.mp, wid, A['items'], bulbs, oth)
        finally:
            OPS_BASE[0] = 0
        cx2 = LAST_CX; tried += 1; n += n2
        if b2[1] is None or not b2[2] or b2[2][0] <= 0 or cx2 is None or cx2.best_idle <= -9.0:
            continue
        g = b2[0] - cx2.best_idle
        if g > chosen[0] + MT_MIN_GAIN:
            chosen = (g, b2, n, ents[oid], O, oth, cx2)
    for c in (_PACKS, _SPL, _LEAVES, _NETS, _RK):
        c.clear()
    LAST_CX = chosen[6]
    note = 'mt %d/%d' % (tried, len(cands))
    if chosen[3] is not enemy:
        note += ' -> %s gain %.3f vs %.3f' % (chosen[3].name, chosen[0], g0)
    return chosen[1], n, chosen[3], chosen[4], chosen[5], note


SUPPORT = False          # team fights: heal / shield / antidote / vitality chips on allied leeks (mk_support)
SUP_PRE = 1.0           # before the search: value per TP >= this x our best damage per TP
SUP_MIN = 5            # after the plan: value per TP >= this
SUP_DMG = 180           # danger on an ally: this much per enemy leek within its MP + 7 cells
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
    elif side == T_ALLY and a.id == AT[0]:
        v *= TUR_SUP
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


DRIP_SUP = False        # area heal chips (drip) join the support step, aimed at allies
TUR_NEAR = False        # before TUR_LATE: the turret bonus only with no enemy leek in our reach this turn


def my_reach(m):
    r = 0
    for x in list(m.weapons or []) + list(m.chips or []):
        try:
            if x is not None and any(f.type in (1, 13) for f in (x.features or [])):
                r = max(r, x.maxRange or 0)
        except Exception:
            pass
    return (m.mp or 0) + r


HEAL_WPN = False        # heal-only weapons (explorer_rifle) heal allies in the support step
HEAL_WPN_WIS = 0      # 0 = no gate; ... only for leeks whose own WIS (buffs left out) is at least this


def base_wis(m):
    w = m.wisdom or 0
    try:
        for e in (m.effects or []):
            if e.type in (E_BUFF_WIS, E_RAW_WIS):
                w -= e.value or 0
    except Exception:
        pass
    return w


def sup_items(m):
    out = []
    for c in (m.chips or []):
        if c is None:
            continue
        it = Item(c, False, m.id)
        if not it.types or not (it.types & SUP_TYPES) or (it.types & OFFENSIVE) or (it.types & MOVE_EFFECTS):
            continue
        if it.self_cast and it.area not in (1, 2, 13) and not (DRIP_SUP and E_HEAL in it.types):
            continue                 # area self chips stay the planner's (drip joins with DRIP_SUP)
        if not any(((e[4] if e[4] is not None else 31) & T_ALLY) for e in it.effects):
            continue
        out.append(it)
    if HEAL_WPN and (not HEAL_WPN_WIS or base_wis(m) >= HEAL_WPN_WIS):
        for w in (m.weapons or []):
            if w is None:
                continue
            it = Item(w, True, m.id)
            if it.area != 1 or not it.types or not it.types <= {E_HEAL}:
                continue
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
            v_self = sup_value(it, m, m, foes, my_d, T_CASTER) if (pre and it.self_cast and it.fx_self and not it.weapon) else 0.0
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


AT = [None]


BLASER = False          # heal allies with a healing laser-line weapon (b_laser) shot along the best line


def heal_line_weapons(m):
    out = []
    for w in (m.weapons or []):
        if w is None:
            continue
        it = Item(w, True, m.id)
        if it.area != 2 or E_HEAL not in it.types:
            continue
        if not any(e[0] == E_HEAL and ((e[4] if e[4] is not None else 31) & T_ALLY) for e in it.effects):
            continue
        out.append(it)
    return out


def blaser_lines(m, it, ents):
    """[(value, target cell, names)] for the 4 lines from our cell; ents: cell -> (entity, is ally)."""
    wis = 1 + max(0, m.wisdom or 0) / 100.0
    st = (1 + max(0, m.strength or 0) / 100.0) * (1 + max(0, m.power or 0) / 100.0)
    H = sum(((e[1] or 0) + (e[2] or 0)) / 2.0 for e in it.effects if e[0] == E_HEAL) * wis
    D = sum(((e[1] or 0) + (e[2] or 0)) / 2.0 for e in it.effects if e[0] == E_DAMAGE) * st
    x, y = cxy(m.cell.id)
    out = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        v = 0.0; tgt = None; names = []; bad = False
        for i in range(it.minr, it.maxr + 1):
            n = Field.cellFromXY(x + dx * i, y + dy * i)
            if n is None or (it.los and n.obstacle):
                break
            if tgt is None:
                tgt = n.id
            e = ents.get(n.id)
            if e is None:
                continue
            ent, ally = e
            life = ent.life or 0; miss = max(0, (ent.maxLife or 0) - life)
            h = min(H, miss); d = min(D, life)
            w = 0.3 if ent.summoned else 1.0
            if ally:
                if d >= life:
                    bad = True; break
                v += w * (TUR_SUP if ent.id == AT[0] else 1.0) * (h - d)
            else:
                v += w * (d - h)
            names.append(('+' if ally else '-') + (ent.name or '?')[:5])
        if not bad and tgt is not None and v > 0:
            out.append((v, tgt, names))
    out.sort(key=lambda z: -z[0])
    return out


def blaser_support(m, thr, pre):
    if not BLASER:
        return ''
    tr = ''
    for it in heal_line_weapons(m):
        for _ in range(it.max_uses):
            if over(0.3):
                return tr
            ents = {}
            for a in Fight.getAliveAllies():
                if a.id != m.id and a.cell is not None and (a.life or 0) > 0:
                    ents[a.cell.id] = (a, True)
            for e in Fight.getAliveEnemies():
                if e.cell is not None and (e.life or 0) > 0:
                    ents[e.cell.id] = (e, False)
            lines = blaser_lines(m, it, ents)
            if not lines:
                break
            v, tgt, names = lines[0]
            sw_ = 0 if (m.weapon is not None and m.weapon.id == it.id) else 1
            cost = it.cost + sw_
            if cost > (m.tp or 0) or v / cost < thr:
                break
            if sw_:
                m.setWeapon(it.obj)
            r = m.useWeaponOnCell(tgt)
            tr += ' | %s %s>%s %.0f:%s' % ('pre' if pre else 'ally', it.name[:7], ','.join(names)[:30], v, r)
            if r is None or r <= 0:
                break
    return tr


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
    if not its and not (BLASER and heal_line_weapons(m)):
        return ''
    AT[0] = turret_id(False)
    thr = SUP_PRE * off_rate(m) if pre else SUP_MIN
    tr = ''; moved = False
    if BLASER:
        tr += blaser_support(m, thr, pre)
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
            if it.weapon:
                if m.weapon is None or m.weapon.id != it.id:
                    if (m.tp or 0) < it.cost + 1:
                        its = [x for x in its if x.id != it.id]; continue
                    m.setWeapon(it.obj)
                if a is None or not m.canUseWeapon(a, it.obj):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useWeapon(a)
            elif a is not None:
                if not m.canUseChip(it.obj, a):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useChip(it.obj, a)
            else:
                r = m.useChipOnCell(it.obj, tgt)
        except Exception:
            r = None
        tr += ' | %s %s>%s %.0f:%s' % ('pre' if pre else 'ally', it.name[:7], (a.name[:6] if a is not None else 'c%d' % tgt), v, r)
        if r is None or r <= 0:
            its = [x for x in its if x.id != it.id]
    if tr:
        log('V10G T%d support%s' % (Fight.turn, tr))
    return tr


AIR_SWING = False
AIR_BUFFS = {E_RAW_STR, E_BUFF_STR, E_RAW_ABS, E_RAW_REL, E_ABS_SHIELD, E_REL_SHIELD, E_RAW_AGI, E_RAW_MAG, E_RAW_SCI,
             E_RAW_POW, E_RAW_RES, E_RAW_WIS}


def air_cell(cell):
    """An empty walkable cell next to `cell` (the target of an air swing), or None."""
    x, y = cxy(cell)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = Field.cellFromXY(x + dx, y + dy)
        if n is not None and not n.obstacle and n.empty:
            return n.id
    return None


def air_swing(used):
    """TP still left at the end of the turn: swings at an empty cell next to us with a weapon whose buff lands on
    the caster whatever it hits; the weapon held before is taken back if a TP is left. Returns the trace."""
    m = me()
    held0 = m.weapon
    tr = ''
    for w in (m.weapons or []):
        if w is None:
            continue
        it = Item(w, True, m.id)
        if not any(x[4] and x[0] in AIR_BUFFS for x in it.fx):
            continue
        n = used.get(it.id, 0); done = 0; tgt = None
        while n < it.max_uses:
            held = m.weapon
            sw = 0 if (held is not None and held.id == it.id) else 1
            if it.cost + sw > (m.tp or 0):
                break
            if tgt is None:
                tgt = air_cell(m.cell.id)
                if tgt is None:
                    break
            if sw:
                m.setWeapon(it.obj)
            r = m.useWeaponOnCell(tgt)
            if r is None or r <= 0:
                break
            n += 1; done += 1
        if done:
            tr += ' | air: %s x%d' % (it.name[:6], done)
    if tr and held0 is not None and (m.weapon is None or m.weapon.id != held0.id) and (m.tp or 0) >= 1:
        m.setWeapon(held0)
    return tr


E_PERMUT = 11          # inversion: caster and target swap cells
TELE_KILL = False       # teleportation ready: an enemy leek out of walking reach that teleport + one item kills becomes the focus
TELE_FLEE = False       # in danger: heal / shield chips, then teleport to the cell farthest from every enemy leek
FLEE_LIFE = 0.35       # ... when our life - what they can deal on our cell next turn < this share of our max life
HUNT_N = 0             # more enemy leeks alive than this: teleport-then-shoot / inversion plans only when they kill (0 = no gate)
FLEE_CELLS = 3
INV_ON = False          # inversion (swap + vulnerability on the focus) as the opener of an attack
INV_CELLS = 6          # attack cells tried for it
JUMP_END_SCAN = 30


def jump_ends(cx, c1, mp, bcell):
    """End cells after a teleport or a swap (the walk cells of the turn's start no longer apply): within `mp` steps
    of c1, the 2 the other enemy leeks threaten least, the 2 farthest from the target, the 2 nearest hidden from it."""
    k = ('j', c1, mp, bcell)
    r = cx.lends.get(k)
    if r is None:
        rc = [(c, st) for c, st in reachable(c1, min(mp, 6)).items() if c != c1]
        r = []
        if rc:
            far = sorted(rc, key=lambda x: (-dist(x[0], bcell), x[1]))[:2]
            hid = [x for x in sorted(rc, key=lambda x: x[1])[:JUMP_END_SCAN] if not geo(x[0], bcell)[1]][:2]
            safe = sorted(rc, key=lambda x: (others_threat(cx, cx.A0, x[0]), -dist(x[0], bcell)))[:2] if cx.others else []
            for c, _ in safe + far + hid:
                if c not in r:
                    r.append(c)
        cx.lends[k] = r
    return r


def one_item_kill(A, Bx, tp, weapon):
    """Conservative kill check, geometry left out: ONE of our ready damage items, repeated as often as `tp` and its
    uses per turn allow, takes Bx to 0."""
    for it in A['items']:
        if not it.offensive or it.special or it.is_si or it.heals_target or not it.harms or it.current_cooldown() > 0:
            continue
        left = tp - (1 if it.weapon and weapon != it.id else 0)
        a = copy_side(A); b = copy_side(Bx); s = {'tp': 0, 'mp': 0}; n = 0
        while left >= it.cost and n < it.max_uses and (n == 0 or it.weapon or it.cooldown == 0):
            apply_item(it, a, b, s); left -= it.cost; n += 1
            if b['life'] <= 0:
                return True
    return False


def tele_kill_target(A, B, enemy, theirs, m):
    """Free-for-all, teleportation ready: an enemy leek beyond walking reach that one teleport + one item kills -
    the one holding the most power (its killer takes half of it). None: keep the focus."""
    foes = [x for x in theirs if not x.summoned and x.cell is not None and (x.life or 0) > 0 and not invincible(x)]
    if len(foes) < 2 or len([a for a in Fight.getAliveAllies() if not a.summoned]) > 1:
        return None
    tp = m.tp or 0; mp = m.mp or 0
    tele = [it for it in A['items'] if E_TELEPORT in it.types and it.current_cooldown() == 0 and it.cost < tp]
    if not tele:
        return None
    T = tele[0]; wid = m.weapon.id if m.weapon is not None else -1
    walk = mp + FFA_REACH
    if dist(A['cell'], B['cell']) <= walk and one_item_kill(A, B, tp, wid):
        return None                    # the focus in walking reach is itself a kill
    maxr = max([it.maxr for it in A['items'] if it.offensive and not it.special and it.harms] + [0])
    far = []
    for x in foes:
        d = dist(A['cell'], x.cell.id)
        if x.id != enemy.id and walk < d <= mp + T.maxr + maxr - 2:
            far.append(((x.life or 0) + (x.absoluteShield or 0), x.id, x))
    far.sort()
    best = None; bk = None
    for _, _, x in far[:3]:
        if one_item_kill(A, snapshot(x, theirs), tp - T.cost, wid):
            k = (-(x.power or 0), x.life or 0, x.id)
            if bk is None or k < bk:
                best, bk = x, k
    return best


FFA = False             # free-for-all scoring while 2+ enemy leeks are alive and we have no allied leek
FFA_POW = 1.0          # weight of the duel against the focus = 1 / n ** FFA_POW (n = enemy leeks alive)
FFA_N = [1]            # this turn: enemy leeks alive when the free-for-all scoring is on, else 1
FFA_W = [1.0]          # this turn: weight of the duel value


def ffa_kill(cx, A1, e, t):
    """Free-for-all, our plan kills the focus: the judge after what the other enemy leeks can do to us on end cell
    e, with the kill's power ours and the victim outlasted."""
    a = copy_side(A1)
    oth = others_exact(cx, A1, e) if EXACT_OTHERS else others_threat(cx, A1, e)
    cx.last_reply = min(a['life'], oth)
    a['life'] -= oth
    return judge_kill(cx, a, cx.B0)


LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)


def turn():
    global LAST_LIVES
    apply_profile()
    if LOADOUT_SW and not LOAD.get('logged'):
        LOAD['logged'] = True
        if LOAD['name'] or LOAD['err'] or LOAD['kind']:
            loadout_log()          # only fights where beforeFight() had something to do: no log noise on the ladder
    boss = boss_on()
    if not boss and pumpkin_on():
        try:
            r = pumpkin_turn()
        except Exception as ex:
            log('PUMPKIN error ' + str(ex)[:200]); r = 'search'
        boss_flush()
        if r is None:
            return
    if boss:
        # Fennel boss: every role is played by 80_boss (boss_turn returns None); if it raises, the combat
        # phase falls back to the boss focus and the normal search below
        try:
            enemy = boss_turn()
        except Exception as ex:
            log('BOSS error ' + type(ex).__name__ + ': ' + str(ex)[:300])
            enemy = None
            try:
                if BOSS['combat']:
                    enemy = boss_focus()
            except Exception:
                enemy = None
        boss_flush()
    else:
        enemy = focus_enemy()
    if enemy is None:
        return
    try:
        refresh_budget()
        for c in (_ctx_cache, _GEO, _GEO_E, _PL, _SPL, _PACKS, _LEAVES, _NETS, _RK):
            c.clear()
        m = me()
        mine = [x for x in Fight.getAliveAllies()]
        theirs = [x for x in Fight.getAliveEnemies()]
        ENEMY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in theirs if x.cell is not None and (x.life or 0) > 0]
        _AIMC.clear()
        ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
        try:
            _at = Fight.getAlliedTurret()
            ALLY_TUR[0] = _at.cell.id if (_at is not None and _at.cell is not None) else None
        except Exception:
            ALLY_TUR[0] = None
        sup_pre = ''
        if SUPPORT and not boss:
            try:
                sup_pre = ally_support(True)
            except Exception as ex:
                log('V10 support error ' + type(ex).__name__ + ': ' + str(ex)[:200])
            if sup_pre:
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
        if (SUM_PRE or PEPPER or SUMMONS) and not boss:
            _sp = summon_pre(enemy)
            if _sp:
                sup_pre += _sp
                mine = [x for x in Fight.getAliveAllies()]
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
        track_burn(m); track_burn(enemy)
        # standoff tracker: turns in a row where neither we nor the enemy lost HP
        lives = (m.life, enemy.life)
        if LAST_LIVES[0] >= 0 and lives[0] >= LAST_LIVES[0] and lives[1] >= LAST_LIVES[1]:
            IDLE[0] += 1
        else:
            IDLE[0] = 0
        LAST_LIVES = lives
        A = snapshot(m, [x for x in mine if not x.summoned] if SUMMONS else mine)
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
        if TELE_KILL and not boss:
            try:
                alt = tele_kill_target(A, B, enemy, theirs, m)
                if alt is not None:
                    log('V10J T%d teleport kill target %s (life %d, power %d) instead of %s' % (
                        Fight.turn, alt.name, alt.life or 0, alt.power or 0, enemy.name))
                    enemy = alt; B = snapshot(enemy, theirs)
            except Exception as ex:
                log('V10 tele error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        if OPP_MODEL and not boss:
            try:
                opp_watch(B)
                if OPP['n']:
                    log('V11O T%d habits %s' % (Fight.turn, opp_note()))
            except Exception as ex:
                log('V11O error ' + type(ex).__name__ + ': ' + str(ex)[:120])
        if COVID_HOLD:
            try:
                anti_watch(B)
            except Exception as ex:
                log('V10 anti error ' + type(ex).__name__ + ': ' + str(ex)[:120])
        w = m.weapon
        bulbs = [bulb_side(x) for x in theirs if x.summoned and (x.life or 0) > 0 and x.cell is not None]
        if SUMMON_W and bulbs:
            log('V10S T%d summon weights %s' % (Fight.turn, ' '.join(
                '%d:%s' % (bs['life'], 'flat' if bs.get('w') is None else '%.2f' % bs['w']) for bs in bulbs)))
        others = [snapshot(x, theirs) for x in theirs if not x.summoned and x.id != enemy.id and alive(x)
                  and (not boss or is_army(x))]        # boss: graal / crystals / chests do not attack
        FFA_N[0] = (1 + len(others)) if (FFA and not boss and others and len([x for x in mine if not x.summoned]) <= 1) else 1
        FFA_W[0] = 1.0 / (FFA_N[0] ** FFA_POW)
        best, n = choose_plan(A, B, A['cell'], m.tp, m.mp, w.id if w is not None else -1, A['items'], bulbs, others)
        mt_note = ''
        if MULTI_TARGET and others and not boss:
            best, n, enemy, B, others, mt_note = multi_target(A, B, enemy, theirs, others, bulbs, m, w.id if w is not None else -1, best, n)
        v, plan, info = best
        if plan is None:
            fallback(enemy)
            return
        desc = ' '.join((s[0] == 'move' and 'M%d' % s[1]) or s[1].name for s in plan)
        if len([a for a in mine if not a.summoned]) > 1:
            log('V10F T%d focus %s (%d)' % (Fight.turn, enemy.name, enemy.life or 0))
        if others and LAST_CX is not None and plan:
            end = next((s[1] for s in reversed(plan) if s[0] == 'move'), A['cell'])
            log('V10D T%d others %d threat here %.0f at end %.0f' % (
                Fight.turn, len(others), others_threat(LAST_CX, A, A['cell']), others_threat(LAST_CX, A, end)))
        log('V10 T%d V=%.3f plans=%d ops=%d dealt=%.0f end_d=%s los=%s reply=%.0f | %s' % (
            Fight.turn, v, n, ops(), info[0], info[1], info[2], info[3] if len(info) > 3 else -1, desc))
        FIRE_ST[0] = (info[3] or 0) if len(info) > 3 else 0
        k_search = cpu_ms()
        cxl = LAST_CX
        if FFA_N[0] > 1:
            log('V10B T%d free-for-all n %d w %.2f | power %d, focus %s power %d life %d, kill gives %d power' % (
                Fight.turn, FFA_N[0], FFA_W[0], A.get('power', 0), enemy.name, B.get('power', 0), B['life'], kill_power(A, B)))
        if cxl is not None and cxl.n_exact:
            log('V10E T%d stop %d exact replies %d on %d enemies, %d cells' % (Fight.turn, OPS_STOP, cxl.n_exact, len(cxl.ocx), len(cxl.oex)))
        if cxl is not None and (cxl.n_wide or mt_note):
            log('V10W T%d stop %d wide %d %s' % (Fight.turn, OPS_STOP, cxl.n_wide, mt_note))
        if COVID_SPREAD and cxl is not None and (A.get('cov') or B.get('cov') or cxl.b_antidote or cxl.b_cleanse):
            log('V10C T%d covid on us %s, on them %s | their antidote ready %d (casts seen %d, kept %d), cleanse ready %d | poison queued on us %.0f, on them %.0f | held %d' % (
                Fight.turn, ('%.0f' % A['cov'][0]) if A.get('cov') else '-', ('%.0f' % B['cov'][0]) if B.get('cov') else '-',
                len(cxl.b_antidote), ANTI_OBS['uses'], ANTI_OBS['skips'], len(cxl.b_cleanse), A['pf'], B['pf'], len(HOLD_IDS)))
        if REPLY_LOG and cxl is not None:
            try:
                rr = run_plan(plan, A, B, A['cell'], m.tp, m.mp, w.id if w is not None else -1)
                if rr is not None and rr[1]['life'] > 0:
                    a2, b2, ec2 = enemy_reply(cxl, rr[0], rr[1], rr[2])
                    g = getattr(cxl, 'dbg')
                    log('V10R T%d end %d them %d tp %d mp %d opts %d cells %d -> from %d f %.2f [%s] dmg %.0f amp %s ret %d over %s' % (
                        Fight.turn, rr[2], B['cell'], g[0], g[1], g[2], len(cxl.enemy_cells(g[1])), g[3], g[4], g[5],
                        rr[0]['life'] - a2['life'], g[6], g[7], over()))
            except Exception as ex:
                log('V10R error ' + str(ex)[:200])
        if DEEP_K and cxl is not None and cxl.deep_log:
            log('V10D T%d %s' % (Fight.turn, cxl.deep_log))
        if cxl is not None:
            log('V10H T%d their heal capacity next turn %.0f' % (Fight.turn, cxl.b_heal_next))
        if cxl is not None and info and info[0] <= 0:
            log('V10A T%d no damage chosen; attacking plans evaluated=%d best=%.3f dealt=%.0f | %s' % (
                Fight.turn, cxl.n_atk, cxl.best_atk[0], cxl.best_atk[1], cxl.best_atk[2]))
        tr = execute(plan, enemy)
        tgt = enemy
        if not alive(tgt):
            # focus died during the plan: spend what is left on the next one
            tgt = focus_enemy()
            if tgt is not None and alive(tgt):
                tr += ' | retarget %s' % tgt.name
        sm_first = not (info and info[0] > 0)          # no damage this turn: summons before the leftover casts
        if SUMMONS and sm_first:
            tr += summon_try(tgt)
        tr += ' | left: ' + (spend_leftover(tgt, A['items'], A, B, LAST_CX, plan_uses(plan))
                             if tgt is not None else 'no enemy')
        if SUMMONS and not sm_first:
            tr += summon_try(tgt)
        if SUPPORT and not boss:
            try:
                tr += ally_support(False)
            except Exception as ex:
                log('V10 support error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        if AIR_SWING:
            try:
                tr += air_swing(plan_uses(plan))
            except Exception as ex:
                log('V10 air error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        if not LAMA[0] and (m.tp or 0) >= 1:
            try:
                m.lama(); LAMA[0] = True; tr += ' | lama'
            except Exception:
                LAMA[0] = True          # not available here: never retry
        log('V10X T%d %s | cell %s tp %s mp %s' % (Fight.turn, tr, m.cell.id, m.tp, m.mp))
        if OPP_MODEL and not boss and alive(enemy) and m.cell is not None and enemy.cell is not None:
            try:
                reach_ = A['mp_live'] + max([it.maxr for it in A['items'] if it.offensive and not it.special] + [0])
                opp_end(B, enemy, dist(m.cell.id, enemy.cell.id) <= reach_)
            except Exception as ex:
                log('V11O error ' + type(ex).__name__ + ': ' + str(ex)[:120])
        if CPU_STOP:
            log('V10K T%d cpu search %d ms, turn %d ms, ops %d' % (Fight.turn, k_search, cpu_ms(), ops()))
    except Exception as ex:
        log('V10 error ' + type(ex).__name__ + ': ' + str(ex)[:300] + err_where(ex))
        fallback(enemy)
