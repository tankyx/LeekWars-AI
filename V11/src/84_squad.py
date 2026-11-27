# ---- squad play (v20): the BlackBooks squad's playbook (153/153 Pumpkin wins; its leeks have our stats).
# They stay ~4 cells from an ally and 6-7 from the nearest mob, spend 94-98% of their TP (v19: 56%):
# rage (TP x (1 + SCI/100), circle 3), reflexes / doping / boots on the cluster, dome + rampart / carapace
# from RES ~490 casters, then every weapon at the open mob, friendly fire accepted (~9% of their damage).
PK_SQUAD_GAP = 3       # wanted distance to the nearest ally when picking a cell
PK_SQUAD_RANGE = 7     # hold this far from the nearest mob while nothing is open
PK_SQ_HEAL_FIRST = 0.55  # heal myself before attacking below this fraction of max life (0 = off)
PK_SQ_RETREAT = 0.3     # below this fraction: no attack - shields, heals, step back (0 = off)
# the scythe (34% of our damage taken, 57% of the deaths in the calibrated sim): 84% of its hits come from the
# pumpkin walking up to a leek that ended its turn 1-4 cells away, mostly with MP left (the winners end 74% of
# their turns 8+ away, v23 56%)
PK_NOCHASE = True      # secondary targets: shots from where I stand only (v23 walked at them with its MP and
                       # fired nothing after 78% of those moves)
PK_SAFE = 2            # 1: shooting / holding cells outside the pumpkin's next walk + scythe (MP + 1), and back
                       # out of it with the MP the shots leave; 2: + its jump (3) when ready
PK_SHIELD_FIRST = True   # shooting from a cell a mob is within 7 of: solidification + fortress + wall before the
                         # shots (the winners take 69% of the mob damage behind 30%+ relative shields, v23 38%)
PK_DISARM = False      # the glowing saber on the pumpkin whenever a leek reaches it (a state lands through Divine
                       # Protection): no scythe on its next turn
PK_AREA_ANY = False    # team buffs (rage, doping, reflexes, boots...) on the cell in range whose area covers the most
                       # leeks, not only on ally cells (rage +4 TP x 3 turns on each leek it covers)
PK_VULN_FOCUS = False  # target choice on effective life: life / (1 + vulnerability) - exasperation adds +20% for a turn
                       # (patch notes; the pumpkin exasperates ~8 times a fight)
PK_DZ: dict = {'v': None}


def _vuln(e):
    """Relative vulnerability (%) on e: E_VULN effects, e.g. exasperation's 20."""
    try:
        return sum(float(f.value or 0) for f in (e.effects or []) if f.type == E_VULN)
    except Exception:
        return 0.0
SQUAD_FF = {'on': False}


def pk_danger_zone():
    """(pumpkin cell, radius) its walk (+ jump) + scythe covers next turn, or None (PK_SAFE off, no pumpkin)."""
    if not PK_SAFE:
        return None
    pk = next((e for e in Fight.getAliveEnemies() if ename(e) == 'evil_pumpkin' and e.cell is not None), None)
    if pk is None or amputated(pk):
        return None             # disarmed: no scythe on its next turn
    r = (pk.maxMP or pk.mp or 3) + 1
    if PK_SAFE >= 2:
        j = next((c for c in (pk.chips or []) if c.name == 'jump'), None)
        try:
            jcd = (j.currentCooldownOf(pk) or 0) if j is not None else 99
        except Exception:
            jcd = 0
        if jcd <= 1:
            r += 3
    return pk.cell.id, r


def in_danger(c):
    dz = PK_DZ['v']
    return dz is not None and dist(c, dz[0]) <= dz[1]


def _sq_step_out():
    """Out of the pumpkin's reach with the MP left: the safe cell nearest the squad, else the farthest."""
    m = me()
    if PK_DZ['v'] is None or (m.mp or 0) <= 0 or pinned() or not in_danger(m.cell.id):
        return
    rc = reachable(m.cell.id, m.mp or 0)
    others = [a.cell.id for a in _mates(False)]
    pc = PK_DZ['v'][0]
    safe = [c for c in rc if not in_danger(c)]
    if safe:
        b = min(safe, key=lambda c: (max(0, min([dist(c, o) for o in others] or [0]) - PK_SQUAD_GAP) * 1.5 +
                                     threat_cells(c) * 0.5 + rc[c] * 0.1, c))
    else:
        b = max(rc, key=lambda c: (dist(c, pc), -rc[c], -c))
    if b != m.cell.id:
        frm = m.cell.id
        m.moveToward(Cell.get(b))
        bnote('step out %d -> %d (pumpkin %d r%d)' % (frm, m.cell.id, pc, PK_DZ['v'][1]))


def _mates(with_me=True):
    m = me()
    return [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None and (with_me or a.id != m.id)]


def _area_ids(ch, cell):
    try:
        return set(c.id for c in (ch.effectiveArea(cell) or []) if c is not None)
    except Exception:
        return set()


def pk_team_cast(n, min_hits=1, who=None):
    """Area chip n on the ally cell whose area covers the most allies (who: a filter on the allies)."""
    m = me(); ch = my_chips().get(n)
    if ch is None or (ch.currentCooldown or 0) > 0 or (m.tp or 0) < (ch.cost or 0):
        return False
    al = [a for a in _mates() if who is None or who(a)]
    if not al:
        return False
    best = None; bv = 0
    cells = [a.cell for a in _mates()]
    if PK_AREA_ANY:
        # any cell in range near an ally, not only the allies' own cells (ally cells first: same pick on ties)
        pk_grid()
        seen = set(c.id for c in cells); rng = ch.maxRange or 8
        for cid in list(_XY):
            if cid in seen or dist(m.cell.id, cid) > rng or not any(dist(cid, b.cell.id) <= 3 for b in al):
                continue
            cc = Cell.get(cid)
            if cc is not None and not cc.obstacle:
                cells.append(cc)
    for cell in cells:
        ids = _area_ids(ch, cell)
        if sum(1 for b in al if b.cell.id in ids) <= bv:
            continue
        try:
            if not m.canUseChipOnCell(ch, cell):
                continue
        except Exception:
            continue
        v = sum(1 for b in al if b.cell.id in ids)
        if v > bv:
            bv, best = v, cell
    if best is None or bv < min_hits:
        return False
    if ok(m.useChipOnCell(ch, best)):
        bnote('%s x%d' % (n, bv))
        return True
    return False


def pk_squad_cell(t):
    """The reachable cell from which a weapon hits t (or, t None / out of reach: the cell nearest the mobs
    at PK_SQUAD_RANGE), closest to the squad."""
    m = me(); rc = reachable(m.cell.id, m.mp or 0)
    others = [a.cell.id for a in _mates(False)]
    mobs = [e.cell.id for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None]

    def near_ally(c):
        return min([dist(c, o) for o in others] or [0])

    cands = {}
    if t is not None:
        for w in (m.weapons or []):
            try:
                for c in (m.weaponCells(t, w) or []):
                    if c.id in rc:
                        cands[c.id] = rc[c.id]
            except Exception:
                pass
    def dz(c):
        return 50 if PK_DZ['v'] is not None and in_danger(c) else 0

    if cands:
        return min(cands, key=lambda c: (max(0, near_ally(c) - PK_SQUAD_GAP) * 2 + cands[c] * 0.2 +
                                          threat_cells(c) * 0.5 + dz(c), c))
    if not mobs:
        return m.cell.id
    if t is not None and t.cell is not None:
        # the open mob is out of reach this turn: close in on it, with the squad
        return min(rc, key=lambda c: (max(0, dist(c, t.cell.id) - PK_SQUAD_RANGE) +
                                       max(0, near_ally(c) - PK_SQUAD_GAP) * 1.5 + rc[c] * 0.05 + dz(c), c))
    return min(rc, key=lambda c: (abs(min(dist(c, x) for x in mobs) - PK_SQUAD_RANGE) +
                                   max(0, near_ally(c) - PK_SQUAD_GAP) * 1.5 + rc[c] * 0.1 + dz(c), c))


def threat_cells(c):
    """Mobs within 7 of c (the army's chips reach 7-10)."""
    return sum(1 for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and dist(c, e.cell.id) <= 7)


def _safe(tag, fn, *args):
    try:
        return fn(*args)
    except Exception as ex:
        bnote('squad %s: %s' % (tag, str(ex)[:80]))
        return None


PK_RAGE_MIN = 2          # rage (TP x (1 + SCI/100), circle 3, 3 turns) only where it covers this many leeks


def _sq_open():
    cast_self('adrenaline')
    pk_team_cast('rage', min_hits=PK_RAGE_MIN)


def _sq_defend():
    """The winners' order: solidification (+180 raw RES) before the RES-scaled shields, knowledge (+250 raw WIS)
    before the WIS-scaled vitality (elevation 80 x (1 + WIS/100), armoring) and heals."""
    m = me()
    threat = threat_cells(m.cell.id) > 0 or Fight.turn <= 2
    if threat:
        cast_self('solidification')
        pk_team_cast('dome', min_hits=2)
        cast_self('fortress'); cast_self('wall')
    mates = _mates(False)
    mates.sort(key=lambda a: (-threat_cells(a.cell.id), (a.life or 0) / max(1, a.maxLife or 1)))
    for n in ('rampart', 'carapace'):
        for a in mates[:3]:
            if threat_cells(a.cell.id) > 0 or Fight.turn <= 2:
                if cast_on(n, a):
                    break
    vit = (ready('elevation') and Fight.turn <= 3) or ready('armoring')
    if vit and ready('knowledge') and (me().tp or 0) >= ccost('knowledge') + 5:
        cast_self('knowledge')
    if Fight.turn <= 3:
        cast_self('elevation')
    cast_self('armoring')


def _sq_target():
    """(target, reach, open mobs): the open mob I can shoot this turn (lowest life first, walking breaks
    ties), else the nearest open mob with reach None."""
    m = me(); vul = pk_vulnerable()
    if not vul:
        return None, None, []
    best = None; bk = None
    for e in vul:
        try:
            r = weapon_reach(e)
        except Exception:
            r = None
        if r is None:
            continue
        life = (e.life or 0) / (1.0 + _vuln(e) / 100.0) if PK_VULN_FOCUS else (e.life or 0)
        k = (life / 1500.0 + r[1] * 0.3 + (2 if PK_DZ['v'] is not None and in_danger(r[0]) else 0), e.id)
        if bk is None or k < bk:
            bk, best = k, (e, r)
    if best is not None:
        return best[0], best[1], vul
    t = min(vul, key=lambda e: (dist(m.cell.id, e.cell.id), e.id))
    return t, None, vul


def _sq_move(t, reach=None):
    m = me()
    if pinned():
        return
    c = reach[0] if reach is not None else pk_squad_cell(t)
    if t is not None:
        bnote('tgt %s d=%d tp=%d mp=%d reach=%s -> %s' % (ename(t), dist(m.cell.id, t.cell.id), m.tp or 0, m.mp or 0,
                                                          reach is not None, c))
    if c is not None and c != m.cell.id:
        m.moveToward(Cell.get(c))


def _sq_buffs():
    pk_team_cast('reflexes')
    pk_team_cast('doping')
    pk_team_cast('seven_league_boots', who=lambda a: a.id != me().id)
    pk_team_cast('acceleration', who=lambda a: a.id != me().id)


def _sq_attack(t, vul):
    SQUAD_FF['on'] = True
    tp0 = me().tp or 0
    try:
        attack(t)
        bnote('atk %s tp %d->%d%s' % (ename(t), tp0, me().tp or 0, '' if t.alive else ' KILLED'))
        rest = [e for e in pk_vulnerable() if e.id != t.id]      # re-read: attack(t) may have killed some
        for e in sorted(rest, key=lambda e: dist(me().cell.id, e.cell.id)):
            if (me().tp or 0) < 2:
                break
            _safe('attack2', attack, e, PK_NOCHASE)
    finally:
        SQUAD_FF['on'] = False


def _sq_heals():
    life = me().life or 0; tot = me().maxLife or 1
    hurt = [a for a in _mates() if (a.life or 0) < (a.maxLife or 1) * 0.75]
    if hurt and ready('knowledge') and (me().tp or 0) >= ccost('knowledge') + 5:
        cast_self('knowledge')
    pk_team_cast('serum', who=lambda a: (a.life or 0) < (a.maxLife or 1) * 0.85)
    if life < tot * 0.5:
        cast_self('regeneration')
    hurt.sort(key=lambda a: (a.life or 0) / max(1, a.maxLife or 1))
    for a in hurt[:2]:
        if (cast_self('remission') if a.id == me().id else cast_on('remission', a)):
            break
    if has('resurrection'):
        pk_rez_ally()


def _sq_close(t):
    if threat_cells(me().cell.id) > 0:
        for n in ('solidification', 'fortress', 'wall', 'armor', 'helmet', 'shield'):
            cast_self(n)
    for n in ('rampart', 'carapace'):
        for a in _mates(False):
            if threat_cells(a.cell.id) > 0 and cast_on(n, a):
                break
    if (me().mp or 0) > 0 and t is None:
        _sq_move(None)
    _sq_step_out()


def _blockers():
    return [a.cell.id for a in Fight.getAliveAllies() if a.cell is not None]


def _spread_cell(frm, cells):
    """The cell farthest from the other blockers (allies, bulbs), not next to a mob."""
    own = [c for c in _blockers() if c != frm]
    mobs = [e.cell.id for e in Fight.getAliveEnemies() if e.cell is not None]
    best = None; bs = -1e9
    for c in cells:
        sc = min([dist(c, o) for o in own] or [20]) - 3 * sum(1 for x in mobs if dist(c, x) <= 2)
        if sc > bs:
            bs, best = sc, c
    return best


def sq_bulb_ai():
    """Squad bulbs (the winners block 9.7 slots a fight, 0.3 resurrections, mostly with bulbs): onto the
    riddle cell once its cycle is out and a brother lies dead, else spread over the map."""
    m = me()
    try:
        c = pk_cycle_cell() if PK_STREAM else None
        dead = [e for e in Fight.getDeadEnemies() if not e.summoned]
    except Exception:
        c, dead = None, []
    if c is not None and dead:
        if m.cell.id == c:
            return
        cell = Cell.get(c)
        if cell is not None and cell.empty and not cell.obstacle:
            rc = reachable(m.cell.id, m.mp or 0)
            if c in rc:
                m.moveToward(cell)
                bnote('bulb onto rez cell %d' % c)
                return
    vul = [e for e in pk_vulnerable()]
    if vul:
        t = min(vul, key=lambda e: dist(m.cell.id, e.cell.id))
        for ch in (m.chips or []):
            try:
                if (ch.currentCooldown or 0) == 0 and (m.tp or 0) >= (ch.cost or 0) and offensive(ch) and m.canUseChip(ch, t):
                    m.useChip(ch, t)
            except Exception:
                pass
    if (m.mp or 0) > 0:
        rc = reachable(m.cell.id, m.mp or 0)
        b = _spread_cell(m.cell.id, list(rc))
        if b is not None and b != m.cell.id:
            m.moveToward(Cell.get(b))


def _sq_heal_self():
    if ready('knowledge') and (me().tp or 0) >= ccost('knowledge') + 5:
        cast_self('knowledge')
    if not cast_self('regeneration'):
        cast_self('remission')
    pk_team_cast('serum')


def _sq_retreat():
    _sq_defend()
    _sq_heal_self()
    a2 = [e for e in Fight.getAliveEnemies() if e.cell is not None and not e.summoned]
    if a2 and (me().mp or 0) > 0 and not pinned():
        me().moveAwayFromEntities(a2)
    bnote('retreat')


def pk_squad_turn():
    PK_DZ['v'] = _safe('danger', pk_danger_zone)
    _safe('block', pk_block)
    _safe('boost', pk_boost_blocker)
    if PK_DISARM and not pinned() and _safe('disarm', disarm, ('evil_pumpkin',)):
        PK_DZ['v'] = _safe('danger', pk_danger_zone)
    _safe('open', _sq_open)
    t, reach, vul = _safe('target', _sq_target) or (None, None, [])
    m = me(); frac = (m.life or 0) / max(1, m.maxLife or 1)
    if PK_SQ_HEAL_FIRST and frac < PK_SQ_HEAL_FIRST:
        _safe('healfirst', _sq_heal_self)
    if PK_SQ_RETREAT and frac < PK_SQ_RETREAT:
        _safe('retreat', _sq_retreat)
        return
    if t is not None and reach is not None:
        # an open mob in reach: strength buffs, walk to the shooting cell, every shot - then the rest
        for n in ('steroid', 'protein'):
            _safe(n, cast_self, n)
        _safe('doping', pk_team_cast, 'doping')
        _safe('move', _sq_move, t, reach)
        if PK_SHIELD_FIRST and threat_cells(me().cell.id) > 0:
            for n in ('solidification', 'fortress', 'wall'):
                _safe(n, cast_self, n)
        _safe('attack', _sq_attack, t, vul)
        _safe('defend', _sq_defend)
        _safe('buffs', _sq_buffs)
    else:
        _safe('move', _sq_move, t)
        _safe('defend', _sq_defend)
        _safe('buffs', _sq_buffs)
    _safe('heals', _sq_heals)
    _safe('close', _sq_close, t if reach is not None else None)


def pumpkin_turn():
    """Play the turn here (squad play). Returns None."""
    if Fight.turn == 1:
        bnote('pumpkin v26')
    pk_listen()
    pk_squad_turn()
    return None


