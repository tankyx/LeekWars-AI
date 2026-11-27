# ---- Evil Pumpkin (boss 3) ---------------------------------------------------------------------
# The pumpkin and its minions open under Divine Protection (state 3, cast by the pumpkin, permanent);
# a mob loses it when its own exasperation crits or when the mob that cast it dies, one target at a
# time. The pumpkin teleports next to a leek and scythes it (~2.8k, the winners take it with 3.3k
# life + T0 shields). Played by squad play below (pk_squad_turn); the V10 search only runs when
# pumpkin_turn() raises.
PUMPKIN: dict = {'on': None}


def pumpkin_on():
    if PUMPKIN['on'] is None:
        try:
            PUMPKIN['on'] = any(ename(e) == 'evil_pumpkin' for e in Fight.getEnemies() if _cls(e) not in ('Leek', 'Me'))
        except Exception:
            PUMPKIN['on'] = False
    return PUMPKIN['on']


def is_invincible(e):
    try:
        return any(f.type == E_ADD_STATE and int(f.value or 0) == ST_INVINCIBLE for f in (e.effects or []))
    except Exception:
        return False


def pk_vulnerable():
    return [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0
            and not is_invincible(e)]


# ---- the pumpkin riddle (forum topic 11152, Pilow's hints: Glagolitic, Concatenation, Factorization) ----
# The squashes announce the next resurrection cell in Glagolitic numerals, one part per mob, at the start
# of their turns. Cell = max over the orderings of the last 3 numbers of the largest divisor <= 612 of
# their concatenation (7643/7643 community triples, 320/320 of our resurrections, known before the
# resurrecting mob's turn). Occupying the cell blocks the resurrection: the mob shouts "kopile!!"
# ("bastard!!") and drops its Divine Protection (86% of the winners' drops).
_GLAG = {}
for _i in range(9):
    _GLAG[0x2C00 + _i] = _i + 1
_GLAG[0x2C09] = 10; _GLAG[0x2C0A] = 10
for _i, _o in enumerate(range(0x2C0B, 0x2C13)):
    _GLAG[_o] = (_i + 2) * 10
for _i, _o in enumerate(range(0x2C13, 0x2C1A)):
    _GLAG[_o] = (_i + 1) * 100
_GLAG[0x2C1B] = 800; _GLAG[0x2C1C] = 900; _GLAG[0x2C1D] = 1000
PK_STREAM = []
PK_CYCLE = {'nums': [], 'k': 3}   # numbers since the last slot word, and the cycle length K


def glag_num(txt):
    try:
        t = 0
        for ch in txt:
            o = ord(ch)
            if 0x2C30 <= o <= 0x2C5E:
                o -= 0x30
            if o not in _GLAG:
                return None
            t += _GLAG[o]
        return t if t > 0 else None
    except Exception:
        return None


def _best_div(n, cap=612):
    for c in range(min(cap, n), 0, -1):
        if n % c == 0:
            return c
    return 0


def _perms(xs):
    if len(xs) <= 1:
        return [list(xs)]
    out = []
    for i in range(len(xs)):
        for rest in _perms(xs[:i] + xs[i + 1:]):
            out.append([xs[i]] + rest)
    return out


def riddle_cell(nums):
    best = 0
    for p in _perms(list(nums)):
        best = max(best, _best_div(int(''.join(str(x) for x in p))))
    return best or None


def pk_listen():
    """Append the enemies' numeric says heard since my last turn to the shared stream, and follow the
    riddle's cycles (sim/README.md, 708 real fights): the mobs say K = min(3, alive mobs) numbers, then the
    next mob holds the slot - "privet brat!" + awakening on the riddle cell of those K numbers, "kopile!!"
    when it is taken, "umri!" when nobody is dead - and a new cycle starts."""
    try:
        heard = Fight.listen() or []
    except Exception:
        heard = []
    foes = set(e.id for e in Fight.getEnemies())
    for h in heard:
        try:
            who, msg = h[0], h[1]
            wid = who.id if hasattr(who, 'id') else int(who)
        except Exception:
            continue
        if wid not in foes or not isinstance(msg, str):
            continue
        v = glag_num(msg.strip())
        if v:
            PK_STREAM.append(v)
            PK_CYCLE['nums'].append(v)
        elif msg.strip().endswith('!'):
            # a slot word: the cycle closes; K for the next one from the mobs alive now
            PK_CYCLE['nums'] = []
            try:
                PK_CYCLE['k'] = max(1, min(3, len([e for e in Fight.getAliveEnemies() if not e.summoned])))
            except Exception:
                PK_CYCLE['k'] = 3


def pk_cycle_cell():
    """The cell the next slot will resurrect on, once its cycle's K numbers are out (else None)."""
    nums = PK_CYCLE['nums']
    k = PK_CYCLE['k']
    if len(nums) < k:
        return None
    return riddle_cell(nums[-k:])


def resurrection_due():
    """The next mob to act holds the riddle's slot: its cycle's K numbers are out and a brother lies dead.
    (v16 used "awakening off cooldown", true on almost every mob turn: blocks on cells of half-said cycles.)"""
    foes = set(e.id for e in Fight.getEnemies())
    # walk the turn order after me: summons in between don't take the duty (v19: 75 missed rezzes had a
    # bulb playing next), and every leek before the slot mob blocks, not only the last one (the winners
    # block 90% of the slots with 2 of their leeks in between, v19 54%)
    try:
        ents = sorted([e for e in list(Fight.getAliveEnemies()) + list(Fight.getAliveAllies())], key=lambda e: e.turnOrder)
        pos = next(i for i, e in enumerate(ents) if e.id == me().id)
    except Exception:
        return False
    holder = None
    for k in range(1, len(ents)):
        e = ents[(pos + k) % len(ents)]
        if getattr(e, 'summoned', False):
            continue
        if e.id in foes:
            holder = e
            break
    if holder is None:
        return False
    try:
        dead = [e for e in Fight.getDeadEnemies() if not e.summoned]
    except Exception:
        dead = []
    if not dead:
        return False
    return pk_cycle_cell() is not None


_BULB_MP = {'prototaxite': 0, 'puny_bulb': 5, 'wizard_bulb': 7, 'savant_bulb': 6, 'lightning_bulb': 6, 'tactician_bulb': 6,
            'rocky_bulb': 3, 'iced_bulb': 4, 'fire_bulb': 5, 'healer_bulb': 6, 'metallic_bulb': 2}   # summons.json max MP (level 300)
# non-critical summons' MP; the prototaxite (range 10, a plant) is summoned straight onto the cell
PK_DIAG = {}
_PK_GRID = {}
_DIAM = {}


def pk_grid():
    """(x, y) -> cell id of every walkable cell (built once per fight)."""
    if not _PK_GRID:
        for i in range(613):
            try:
                c = Cell.get(i)
            except Exception:
                c = None
            if c is not None and not c.obstacle:
                _XY[i] = (c.x, c.y)
                _PK_GRID[(c.x, c.y)] = i
    return _PK_GRID


def _diamond(lo, hi):
    k = (lo, hi)
    if k not in _DIAM:
        _DIAM[k] = [(dx, dy) for dx in range(-hi, hi + 1) for dy in range(abs(dx) - hi, hi - abs(dx) + 1)
                    if abs(dx) + abs(dy) >= lo]
    return _DIAM[k]


def _around(cells, lo, hi, free):
    """Cells of `free` at distance lo..hi from some cell of `cells`."""
    G = pk_grid(); out = set()
    for s in cells:
        x, y = _XY[s]
        for dx, dy in _diamond(lo, hi):
            n = G.get((x + dx, y + dy))
            if n is not None and n in free:
                out.add(n)
    return out


def _walk(start, cap, free):
    """BFS over `free` cells from start: {cell: steps <= cap}."""
    G = pk_grid(); seen = {start: 0}; fr = [start]
    for step in range(1, cap + 1):
        nx = []
        for c in fr:
            x, y = _XY[c]
            for n in (G.get((x + 1, y)), G.get((x - 1, y)), G.get((x, y + 1)), G.get((x, y - 1))):
                if n is not None and n not in seen and n in free:
                    seen[n] = step; nx.append(n)
        fr = nx
        if not fr:
            break
    return seen


def _pk_free():
    occ = set()
    for e in list(Fight.getAliveAllies() or []) + list(Fight.getAliveEnemies() or []):
        if e.cell is not None:
            occ.add(e.cell.id)
    return set(pk_grid().values()) - occ


PK_TELE_LIFE = 0.6     # body block by teleport needs this much life, or an ally within 5 of the cell
PK_TELE_ALONE = False  # teleport onto the cell even with no ally near it
PK_PIN: dict = {'id': None, 'turn': None, 'cell': None}   # my body blocks the rez cell: no move for the rest of the turn


def pin_here(c):
    try:
        PK_PIN.update(id=me().id, turn=Fight.turn, cell=c)
    except Exception:
        pass


def pinned():
    """v22: live, 0.3 rezzes a fight came from leeks that walked / teleported onto the rez cell, then left it
    to attack or regroup in the same turn."""
    try:
        m = me()
        return PK_PIN['id'] == m.id and PK_PIN['turn'] == Fight.turn and m.cell is not None and m.cell.id == PK_PIN['cell']
    except Exception:
        return False


def _summonable(x, bn, starts, to_c):
    """A start cell of the bulb within the chip's range of x and in sight from x (summons need line of sight:
    live, 50 of 172 'out of reach' had a relay plan that then found no cell in sight)."""
    m = me(); ch = my_chips()[bn]
    lo, hi = (ch.minRange or 1), (ch.maxRange or 3)
    for s in sorted(starts, key=lambda s: to_c[s]):
        cs = Cell.get(s)
        if cs is None or not cs.empty:
            continue
        d = dist(x, s)
        if d < lo or d > hi:
            continue
        try:
            if Field.lineOfSight(x, s, [m]):
                return True
        except Exception:
            return True
    return False


def pk_relay_plan(c):
    """Hakuzu's first-turn block (the winners' T0 warty drop, 101 fights): boots, walk, maybe a jump, then
    summon a bulb within its MP of the rez cell - the bulb plays right after me, before the mob, and
    walks onto it. Reach ~ MP + boots + 3 (jump) + summon range + bulb MP. The plans, cheapest by TP first
    (walking before a teleport): (tp, jump, boots, bulb, cast-from cells, bulb start cells, ...), or None."""
    m = me(); mine = m.cell.id
    free = _pk_free(); freeme = free | {mine}
    tp = m.tp or 0; mp = m.mp or 0
    to_c = _walk(c, 8, freeme)
    slb = max(1, int(round(0.5 * (1 + (m.science or 0) / 100.0))))   # +1 at SCI 0-57, +2 at 218, +3 at 460-580
    boots = [(n, g) for n, g in (('leather_boots', 2), ('seven_league_boots', slb)) if ready(n)]
    opts = [[]] + [[x] for x in boots] + ([boots] if len(boots) > 1 else [])
    walks = {}
    plans = []
    jt = ccost('jump') if ready('jump') else None
    tele = ccost('teleportation') if ready('teleportation') else None
    PK_DIAG.clear()
    for bn in ('prototaxite', 'puny_bulb', 'rocky_bulb', 'iced_bulb', 'fire_bulb', 'healer_bulb', 'wizard_bulb', 'savant_bulb',
               'lightning_bulb', 'tactician_bulb', 'metallic_bulb'):
        if bn not in my_chips():
            continue
        if not ready(bn) or ccost(bn) > tp:
            PK_DIAG[bn] = 'cd' if not ready(bn) else 'tp'
            continue
        ch = my_chips()[bn]
        lo, hi = (ch.minRange or 1), (ch.maxRange or 3)
        starts = set(x for x, k in to_c.items() if k <= _BULB_MP[bn] and x in free)
        if not starts:
            PK_DIAG[bn] = 's0'
            continue
        frm = _around(starts, lo, hi, freeme)
        if bn == 'prototaxite':
            # a plant goes straight onto the cell: keep the cast cells that see it (v14: 27 plans failed on LoS)
            try:
                frm = set(x for x in frm if Field.lineOfSight(x, c, [m]))
            except Exception:
                pass
            if not frm:
                PK_DIAG[bn] = 'los'
                continue
        hop = _around(frm, 1, 3, freeme) if jt is not None else set()
        if tele is not None and ccost(bn) + tele <= tp:
            # walk first, then teleport (12, no LoS) onto a cell the bulb can be summoned from: reach ~MP + 12 +
            # summon range + bulb MP (replay of the 8-leek batch: 74/81 missed rezzes in reach vs 43 without)
            if 0 not in walks:
                walks[0] = _walk(mine, mp, freeme)
            R0 = sorted(walks[0], key=lambda x: walks[0][x])
            land = {}
            for x in frm:
                if x == mine:
                    continue
                w = next((w for w in R0 if 1 <= dist(w, x) <= 12), None)
                if w is not None:
                    land[x] = w
            if land:
                plans.append((ccost(bn) + tele, False, 0, bn, [], frm, starts, to_c, land))
        for bs in opts:
            cb = sum(ccost(n) for n, _ in bs); extra = sum(g for _, g in bs)
            if extra not in walks:
                walks[extra] = _walk(mine, mp + extra, freeme)
            R = walks[extra]
            for jump in (False, True):
                if jump and jt is None:
                    continue
                cost = ccost(bn) + cb + ((jt or 0) if jump else 0)
                if cost > tp:
                    continue
                pool = hop if jump else frm
                if any(x in pool for x in R):
                    plans.append((cost, jump, len(bs), bn, bs, frm, starts, to_c, None))
                    break
        if bn not in PK_DIAG:
            PK_DIAG[bn] = 'ok' if any(p[3] == bn for p in plans) else 'far f%d' % len(frm)
    if not plans:
        return None
    # a teleport (cooldown 10) only when walking can't make it
    plans.sort(key=lambda p: (p[8] is not None, p[0], p[1], p[2]))
    return plans


def pk_relay(c, plan):
    cost, jump, _, bn, bs, frm, starts, to_c, land = plan
    m = me()
    if land:
        # teleport onto the landing cell farthest from the army (v7: a lone teleport into it cost the leek)
        foes = [e.cell.id for e in army() if e.cell is not None]
        mates = [a.cell.id for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None and a.id != m.id]
        def safety(x):
            return (min([dist(x, f) for f in foes] or [99]) + (2 if any(dist(x, a) <= 4 for a in mates) else 0), -dist(x, c))
        cand = [x for x in sorted(land, key=safety, reverse=True) if bn == 'prototaxite' or _summonable(x, bn, starts, to_c)][:4]
        if not cand:
            return False
        for x in cand:
            w = land[x]
            if w != m.cell.id:
                m.moveToward(Cell.get(w))
            if 1 <= dist(m.cell.id, x) <= 12 and Cell.get(x).empty and ok(m.useChipOnCell(my_chips()['teleportation'], Cell.get(x))):
                break
        if m.cell.id not in frm:
            bnote('rez cell %d: relay teleport failed' % c)
            return False
        jump = False
    for n, _ in bs:
        cast_self(n)
    free = _pk_free(); freeme = free | {m.cell.id}
    R = _walk(m.cell.id, m.mp or 0, freeme)
    pool = _around(frm, 1, 3, freeme) if jump else frm
    xs = [x for x in R if x in pool]
    if not xs:
        bnote('rez cell %d: relay walk failed (mp %d)' % (c, m.mp or 0))
        return False
    xs.sort(key=lambda x: (R[x], dist(x, c)))
    if bn != 'prototaxite':
        if jump:
            def landing_ok(x):
                return any(1 <= dist(x, j) <= 3 and Cell.get(j).empty and _summonable(j, bn, starts, to_c) for j in frm)
            good = [x for x in xs[:12] if landing_ok(x)]
        else:
            good = [x for x in xs[:20] if _summonable(x, bn, starts, to_c)]
        if not good:
            return False                    # nothing in sight: the caller tries the next plan, I haven't moved
        xs = good
    x = xs[0]
    if x != m.cell.id:
        m.moveToward(Cell.get(x))
    if jump and m.cell.id not in frm:
        js = sorted((j for j in frm if 1 <= dist(m.cell.id, j) <= 3 and Cell.get(j).empty), key=lambda j: (
            not (bn == 'prototaxite' or _summonable(j, bn, starts, to_c)), dist(j, c)))
        for j in js:
            if ok(m.useChipOnCell(my_chips()['jump'], Cell.get(j))):
                break
    ch = my_chips()[bn]
    for s in sorted(starts, key=lambda s: to_c[s]):
        cs = Cell.get(s)
        if not cs.empty:
            continue
        try:
            if not m.canUseChipOnCell(ch, cs):
                continue
        except Exception:
            continue
        if ok(m.summon(ch, cs, plant_ai if bn == 'prototaxite' else sq_bulb_ai)):
            bnote('BLOCK rez cell %d: %s at %d (walk %d)%s%s%s' % (c, bn, s, to_c[s], ' +jump' if jump else '',
                                                                ' +' + '+'.join(n for n, _ in bs) if bs else '',
                                                                ' +teleport' if land else ''))
            return True
    bnote('rez cell %d: no %s cell in sight from %d' % (c, bn, m.cell.id))
    return False


def pk_block():
    """Block the predicted resurrection cell, only when the next mob to act is about to resurrect: my bulb
    if one reaches, a summon on it, a bulb relay, else my own body."""
    if len(PK_STREAM) < 1 or not resurrection_due():
        return False
    c = pk_cycle_cell()
    if c is None:
        return False
    cell = Cell.get(c) if hasattr(Cell, 'get') else None
    if cell is None or cell.obstacle:
        return False
    if not cell.empty:
        bnote('rez cell %d already blocked' % c)
        return False
    m = me()
    # 0) one of my bulbs plays right after me and can walk onto it: leave it to the bulb
    try:
        for b in (m.summons or []):
            if b.cell is not None and b.alive and c in reachable(b.cell.id, b.maxMP or b.mp or 0):
                bnote('rez cell %d: my %s will take it' % (c, ename(b)))
                return True
    except Exception:
        pass
    # 1) a summon straight on it: Prototaxite reaches 10, a puny bulb 3
    for n in ('prototaxite', 'puny_bulb', 'corn'):
        if not ready(n) or (m.tp or 0) < ccost(n):
            continue
        try:
            if m.canUseChipOnCell(my_chips()[n], cell):
                if ok(m.summon(my_chips()[n], cell, sq_bulb_ai if n == 'puny_bulb' else plant_ai)):
                    bnote('BLOCK rez cell %d with %s' % (c, n))
                    return True
        except Exception:
            pass
    # 2) a bulb relay (boots, walk, jump, summon within the bulb's MP of the cell)
    plans = []
    try:
        plans = pk_relay_plan(c) or []
    except Exception as ex:
        bnote('relay plan error %s' % str(ex)[:80])
    for plan in plans[:5]:
        c0, t0 = m.cell.id, m.tp or 0
        if pk_relay(c, plan):
            return True
        if m.cell.id != c0 or (m.tp or 0) != t0:
            break                           # this one moved / spent: no clean retry
    # 3) my own body: walk, else jump (3, no LoS), else teleport (12, no LoS) next to an ally
    rc = reachable(m.cell.id, m.mp or 0)
    if c in rc:
        m.moveToward(cell)
        if m.cell.id == c:
            bnote('BLOCK rez cell %d by walking onto it' % c)
            pin_here(c)
            return True
    mates = [a.cell.id for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None and a.id != m.id]
    # v15: every summon on cooldown (v14: puny 98, wizard 62 of 118 misses) - walk, then teleport my own body
    # onto the cell when I can afford the risk (a drop is the only way to hurt the mobs)
    healthy = (m.life or 0) >= (m.maxLife or 1) * PK_TELE_LIFE
    if ready('teleportation') and (m.tp or 0) >= ccost('teleportation') and (healthy or any(dist(c, x) <= 5 for x in mates)):
        rc2 = reachable(m.cell.id, m.mp or 0)
        ws = sorted((x for x in rc2 if 1 <= dist(x, c) <= 12), key=lambda x: rc2[x])
        if ws:
            if ws[0] != m.cell.id:
                m.moveToward(Cell.get(ws[0]))
            try:
                if 1 <= dist(m.cell.id, c) <= 12 and ok(m.useChipOnCell(my_chips()['teleportation'], cell)) and m.cell.id == c:
                    bnote('BLOCK rez cell %d: walk + teleport onto it' % c)
                    pin_here(c)
                    return True
            except Exception:
                pass
    for n in ('jump', 'teleportation'):
        if not ready(n) or (m.tp or 0) < ccost(n):
            continue
        if n == 'teleportation' and not PK_TELE_ALONE and not any(dist(c, x) <= 5 for x in mates):
            continue                # a lone teleport into the army cost the leek (v7)
        try:
            if m.canUseChipOnCell(my_chips()[n], cell):
                if ok(m.useChipOnCell(my_chips()[n], cell)) and m.cell.id == c:
                    bnote('BLOCK rez cell %d with %s' % (c, n))
                    pin_here(c)
                    return True
        except Exception:
            pass
    bnote('rez cell %d out of reach (d=%d, tp %d mp %d) %s' % (c, dist(m.cell.id, c), m.tp or 0, m.mp or 0,
          ' '.join('%s:%s' % (k[:4], v) for k, v in PK_DIAG.items())))
    return False




def pk_rez_ally():
    """Bring back the dead leek with the most max life on the free cell (1-2 away, in sight) farthest from
    the army."""
    m = me()
    if not ready('resurrection') or (m.tp or 0) < ccost('resurrection'):
        return False
    try:
        dead = [e for e in Fight.getDeadAllies() if not e.summoned]
    except Exception:
        return False
    if not dead:
        return False
    e = max(dead, key=lambda x: (x.maxLife or 0, x.id))
    foes = [a.cell.id for a in army()]
    best = None; bs = -1
    pk_grid()
    for c in list(_XY):
        d = dist(m.cell.id, c)
        if d < 1 or d > 2:
            continue
        cell = Cell.get(c)
        if cell is None or cell.obstacle or not cell.empty:
            continue
        try:
            if not Field.lineOfSight(m.cell.id, c, [m]):
                continue
        except Exception:
            pass
        sc = min([dist(c, f) for f in foes] or [99])
        if sc > bs:
            bs, best = sc, c
    if best is None:
        return False
    if ok(m.resurrect(e, best)):
        bnote('REZ ally %s at %d' % (ename(e), best))
        return True
    bnote('rez ally %s failed at %d' % (ename(e), best))
    return False


def _mp_buffed(a):
    try:
        return any(f.type in (E_BUFF_MP, 31) for f in (a.effects or []))     # 31 = raw MP buff (leather boots)
    except Exception:
        return False


PK_BOOSTS = ('seven_league_boots',)   # SCI-scaled boosts a high-SCI leek casts on the next blockers (MP: boots,
                                      # acceleration; TP: rage) - each once a turn, on a blocker without it


def pk_boost_blocker():
    """A high-SCI leek's MP / TP boosts (x (1 + SCI/100)) on the allies who block next - the ones playing right
    before a mob, in turn order after me (myself included, next round): more reach for the relay."""
    m = me()
    if (m.science or 0) < 200:
        return False
    chips = [n for n in PK_BOOSTS if ready(n) and (m.tp or 0) >= ccost(n)]
    if not chips:
        return False
    try:
        ents = sorted([e for e in list(Fight.getAliveEnemies()) + list(Fight.getAliveAllies()) if e.cell is not None],
                      key=lambda e: e.turnOrder)
    except Exception:
        return False
    foes = set(e.id for e in Fight.getEnemies())
    pos = next((i for i, e in enumerate(ents) if e.id == m.id), None)
    if pos is None:
        return False
    n = len(ents)
    blockers = []
    for k in range(1, n + 1):
        a = ents[(pos + k) % n]
        if a.id in foes or a.summoned:
            continue
        nxt = ents[(pos + k + 1) % n]
        if nxt.id in foes and not nxt.summoned:
            blockers.append((a, nxt))
    did = False
    for name in chips:
        for a, nxt in blockers:
            if _mp_buffed(a):
                continue
            try:
                if m.canUseChip(my_chips()[name], a) and cast_on(name, a):
                    bnote('%s on %s (blocks %s)' % ('boots' if name == 'seven_league_boots' else name, ename(a), ename(nxt)))
                    did = True
                    break
            except Exception:
                pass
    return did


