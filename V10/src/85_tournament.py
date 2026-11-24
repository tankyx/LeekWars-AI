# ---- 85_tournament: what the AI tournaments of 2026-11 added (docs/ai_tournament_findings_2026-11.md) ----
# Every switch is off by default, so ladder builds are unchanged; the tournament file is this source built with
#   SUMMONS=True AIR_SWING=True EXACT_OTHERS=2 CHIP_AIM=True WARM_FRAC=0.85   (tools/ait/build_from_src.py)
SUMMONS = False        # summon chips and the summon-only buffs, with the TP the plan leaves; our own summons no longer
                       # count in our snapshot; effects flagged for summons only no longer "land" on us
AIR_SWING = False      # TP still left at the end of the turn: swings of a weapon whose buff is flagged on-caster
                       # (broadsword +40 STR, sword 8% shield: stacking) at an empty cell; previous weapon taken back
EXACT_OTHERS = 0       # team fights: this many non-focus enemy leeks get the exact reply search on each end cell
                       # (0 = range-only guess for all). Server rig 2026-11-24: 14 of 16 with 2
CHIP_AIM = False       # support chips with an area: aimed where they catch allies / multiplied targets, never enemies;
                       # a chip multiplied by its targets (vampirization) is not cast with none in reach
AIR_BUFFS = {E_RAW_STR, E_BUFF_STR, E_RAW_ABS, E_RAW_REL, E_ABS_SHIELD, E_REL_SHIELD, E_RAW_AGI, E_RAW_MAG, E_RAW_SCI,
             E_RAW_POW, E_RAW_RES, E_RAW_WIS}
ALLY_ENTS = []         # (cell, is summon) of our team's other entities this turn (set in turn() when CHIP_AIM)
ENEMY_ENTS = []        # (cell, is summon) of the enemy entities this turn
_AIMC = {}             # (item id, cast cell) -> (aim cell, targets of its multiplied effects or -1, score); per turn
_AREA_R = {3: 1, 4: 2, 5: 3, 6: 2, 7: 3, 8: 1, 9: 2, 10: 3, 11: 1, 12: 2}


# ---- AI tournament: summons (bulbs, corn) and the summon-only buffs, played with the TP the plan leaves
SUMMON_CHIPS = ('fire_bulb', 'iced_bulb', 'rocky_bulb')        # corn left out: a plant next to us walled us in on tight maps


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


def summon_phase(enemy):
    """Summon what is ready (the free cell nearest the enemy), then the summon-only buffs on our best attack bulb."""
    m = me(); trace = []
    if m.cell is None or enemy is None or not alive(enemy) or enemy.cell is None:
        return ''
    chips = my_chips(); ec = enemy.cell.id
    for n in SUMMON_CHIPS:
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
                cand.append((dist(c.id, ec), c.id, c))
        cand.sort(key=lambda t: (t[0], t[1]))
        fn = plant_ai if n == 'corn' else bulb_ai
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
            if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):
                continue
            try:
                if m.canUseChip(ch, b) and ok(m.useChip(ch, b)):
                    trace.append('%s>%s' % (n[:5], (b.name or '?')[:5]))
            except Exception as ex:
                trace.append('%s err %s' % (n, str(ex)[:60]))
    return ' '.join(trace)


def summon_try(enemy):
    try:
        s = summon_phase(enemy)
        return (' | sum: ' + s) if s else ''
    except Exception as ex:
        log('V10 summon error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return ''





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


def other_crude(cx, a, k, d, ab, rl):
    """Range-only guess for other enemy k at distance d (the per-enemy part of others_threat)."""
    key = (k, d, ab, rl)
    v = cx.oth.get(key)
    if v is None:
        O, offs = cx.others[k]
        dk = (k, ab, rl)
        dm = cx.oth_dm.get(dk)
        if dm is None:
            dm = {}
            for it in offs:
                ta = copy_side(a); to = copy_side(O)
                hit = apply_item(it, to, ta, {'tp': 0, 'mp': 0})
                dm[it.id] = hit + max(0.0, ta['groups'].get('poison', 0) - a['groups'].get('poison', 0))
            cx.oth_dm[dk] = dm
        v = 0.0; tp = O['tp_live']; mp = O['mp_live']
        for it in sorted([i for i in offs if d <= mp + i.maxr and dm.get(i.id, 0) > 0],
                         key=lambda i: -dm[i.id] / max(1, i.cost)):
            n = 0
            while n < it.max_uses and it.cost <= tp and (n == 0 or it.weapon or it.cooldown == 0):
                v += dm[it.id]; tp -= it.cost; n += 1
        cx.oth[key] = v
    return v


def others_exact(cx, a, cell):
    """others_threat with the EXACT_OTHERS most threatening enemies on `cell` searched exactly (x OTHERS_W)."""
    if not cx.others:
        return 0.0
    ab, rl = int(a['abs']), int(a['rel'])
    ck = (cell, ab, rl, int(a['life'] // 100))
    v = cx.oex.get(ck)
    if v is not None:
        return v
    per = []
    for k in range(len(cx.others)):
        g = other_crude(cx, a, k, dist(cx.others[k][0]['cell'], cell), ab, rl)
        if g > 0:
            per.append((-g, k))
    per.sort()
    tot = 0.0; n = 0
    for ng, k in per:
        if n < EXACT_OTHERS and not over(0.9):
            cxo = cx.ocx.get(k)
            if cxo is None:
                cxo = cx.ocx[k] = Ctx(cx.A0, cx.others[k][0])
            a2, b2, ec2 = enemy_reply(cxo, a, cxo.B0, cell)
            tot += max(0.0, a['life'] - a2['life']); n += 1; cx.n_exact += 1
        else:
            tot -= ng
    v = OTHERS_W * tot
    cx.oex[ck] = v
    return v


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
