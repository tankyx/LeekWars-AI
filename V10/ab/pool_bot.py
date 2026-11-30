STYLE = 'rusher'
P = {}
# Opponent-pool bot (tools/ait/pool.py): one simple, kit-agnostic play style, read from the engine's item data.
# idle    never acts
# buffer  self buffs / shields / heals on cooldown, walks 2 turns toward the centre, parks; never attacks
# rusher  closest firing cell (or straight at the enemy), every attack it can afford, buffs when close
# sniper  parks after turn 2; shields when the enemy can reach it, fires whatever reaches from its cell
# kiter   fires from the reachable firing cell farthest from the enemy, then backs away with the MP left
# turtle  heals below 75%, shields when threatened, then attacks like the rusher
# field   the round 13 night-1 FIELD profile (measured on the 432 top-10 vs kiter fights): heal (remission)
#         below 70%, shield when the enemy can reach, fire from the farthest firing cell (flame thrower
#         first, then toxin), back off with the MP left. For A/Bs the scripted kiter cannot rank.
# clone   a real opponent's habits (P, from its fights: tools/ait/clone_prof.py): heal threshold, when it shields,
#         protein only right before a strike or on cooldown, whether it fires into a shield unbuffed, range, kite, item mix
DMG = {1, 13}                                         # damage, poison
OFF = {1, 13, 9, 17, 18, 19, 24, 26, 27, 30, 47}      # + debuffs, shackles, vulnerability, nova
HEAL = {2, 12}
SHIELD = {5, 6, 20, 37, 54}
BUFF = {3, 4, 7, 8, 21, 22, 31, 32, 38, 39, 40, 41, 42, 44, 52}
MOVE = {10, 11, 14, 46, 51, 53}
FIELD_MIX = {'flame_thrower': 10, 'toxin': 5, 'capsaicin': 4, 'bazooka': 3, 'meteorite': 2, 'axe': 1,
             'sword': .5, 'punishment': .5, 'tranquilizer': .2, 'soporific': .2}


class It:
    def __init__(self, o, w):
        self.o = o; self.w = w; self.name = o.name; self.cost = o.cost or 0; self.minr = o.minRange or 0; self.maxr = o.maxRange or 0
        self.los = bool(o.needsLos)
        self.f = [(f.type, ((f.minValue or 0) + (f.maxValue or 0)) / 2.0, f.targets) for f in (o.features or [])]
        self.types = set(x[0] for x in self.f)
        self.off = bool(self.types & OFF) and not (self.types & MOVE)
        self.dmg = sum(x[1] for x in self.f if x[0] in DMG)
        self.self_ = bool(self.types) and not self.off and not (self.types & MOVE)

    def cd(self):
        if self.w:
            return 0
        try:
            return self.o.currentCooldown or 0
        except Exception:
            return 0


def kit(m):
    return [It(x, True) for x in (m.weapons or []) if x is not None] + [It(x, False) for x in (m.chips or []) if x is not None]


def foe():
    es = [e for e in Fight.getAliveEnemies() if e.cell is not None]
    leeks = [e for e in es if not e.summoned] or es
    if not leeks:
        return None
    return min(leeks, key=lambda e: dist(Fight.me.cell, e.cell))


def cxy(c):
    return c.x, c.y


def reach(m):
    """cell id -> walking steps, within our MP."""
    src = m.cell; out = {src.id: 0}; fr = [src]; step = 0
    while fr and step < (m.mp or 0):
        step += 1; nx = []
        for c in fr:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = Field.cellFromXY(c.x + dx, c.y + dy)
                if n is None or n.id in out or n.obstacle or not n.empty:
                    continue
                out[n.id] = step; nx.append(n)
        fr = nx
    return out


def dist(a, b):
    return abs(a.x - b.x) + abs(a.y - b.y)


def can_hit(it, c, t):
    d = dist(c, t.cell)
    if d < it.minr or d > it.maxr:
        return False
    if not it.los:
        return True
    try:
        return bool(Field.lineOfSight(c.id, t.cell.id, [Fight.me]))
    except Exception:
        return bool(Field.lineOfSight(c.id, t.cell.id))


def fire_all(m, t, ks, mix=None):
    key = (lambda k: -(mix.get(k.name, 0) * 100 + k.dmg / max(1, k.cost))) if mix else (lambda k: -(k.dmg / max(1, k.cost)))
    for it in sorted([k for k in ks if k.off], key=key):
        for _ in range(8):
            if t is None or not t.alive or (m.tp or 0) < it.cost:
                break
            try:
                if it.w:
                    held = m.weapon.id if m.weapon is not None else None
                    if held != it.o.id:
                        if (m.tp or 0) < it.cost + 1 or not m.canUseWeapon(t, it.o):
                            break
                        m.setWeapon(it.o)
                    if not m.canUseWeapon(t) or not ((m.useWeapon(t) or 0) > 0):
                        break
                else:
                    if not m.canUseChip(it.o, t) or not ((m.useChip(it.o, t) or 0) > 0):
                        break
            except Exception:
                break


def cast_self(m, ks, want):
    for it in ks:
        if it.self_ and (it.types & want) and it.cd() == 0 and (m.tp or 0) >= it.cost:
            try:
                if m.canUseChip(it.o, m):
                    m.useChip(it.o, m)
            except Exception:
                pass


def threat(t):
    """the enemy's next-turn reach (MP + its longest attack)."""
    r = 0
    try:
        for it in kit(t):
            if it.off:
                r = max(r, it.maxr)
    except Exception:
        r = 8
    return (t.mp or 0) + r


def go(m, cid):
    if cid is not None and cid != m.cell.id:
        try:
            m.moveToward(Cell.get(cid))
        except Exception:
            pass


def fire_cells(m, t, ks, rc):
    offs = [k for k in ks if k.off and k.cost <= (m.tp or 0)]
    return [c for c in rc if any(can_hit(k, Cell.get(c), t) for k in offs)]


def turn():
    if STYLE == 'idle':
        return
    m = Fight.me; t = foe(); ks = kit(m)
    if t is None:
        return
    d = dist(m.cell, t.cell); thr = threat(t) + 1
    if STYLE == 'clone':
        clone_turn(m, t, ks, d, thr)
        return
    if STYLE == 'buffer':
        if (m.life or 0) < (m.maxLife or 1) * 0.85:
            cast_self(m, ks, HEAL)
        cast_self(m, ks, SHIELD | BUFF)
        if Fight.turn <= 2:
            go(m, 306)
        return
    if STYLE == 'turtle':
        if (m.life or 0) < (m.maxLife or 1) * 0.75:
            cast_self(m, ks, HEAL)
        if d <= thr:
            cast_self(m, ks, SHIELD)
    if STYLE == 'sniper':
        if Fight.turn <= 2:
            go(m, 306)
        if d <= thr:
            cast_self(m, ks, SHIELD | BUFF)
        fire_all(m, t, ks)
        return
    rc = reach(m)
    fc = fire_cells(m, t, ks, rc)
    if STYLE in ('rusher', 'turtle'):
        if d <= (m.mp or 0) + 10:
            cast_self(m, ks, BUFF)
        if fc:
            go(m, min(fc, key=lambda c: rc[c]))
        else:
            try:
                m.moveToward(t.cell)
            except Exception:
                pass
        fire_all(m, t, ks)
        if (m.life or 0) < (m.maxLife or 1) * 0.6:
            cast_self(m, ks, HEAL)
        cast_self(m, ks, SHIELD)
        return
    if STYLE == 'field':
        # measured top-10 mix vs kiters (TP/turn): flame 3.0, heal 2.8, shield 2.4, poison 1.7, buff 2.0
        if Fight.turn <= 2:
            cast_self(m, ks, BUFF)
        if (m.life or 0) < (m.maxLife or 1) * 0.70:
            cast_self(m, ks, HEAL)
        if d <= thr:
            cast_self(m, ks, SHIELD)
        if fc:
            go(m, max(fc, key=lambda c: (dist(Cell.get(c), t.cell), -rc[c])))
            fire_all(m, t, ks, FIELD_MIX)
            try:
                m.moveAwayFrom(t)
            except Exception:
                pass
            return
        if d > thr + 2:
            best = min(rc, key=lambda c: abs(dist(Cell.get(c), t.cell) - (thr + 1)))
            go(m, best)
        return
    if STYLE == 'kiter':
        if fc:
            go(m, max(fc, key=lambda c: (dist(Cell.get(c), t.cell), -rc[c])))
            cast_self(m, ks, BUFF)
            fire_all(m, t, ks)
            try:
                m.moveAwayFrom(t)
            except Exception:
                pass
        elif d > thr + 2:
            # close in, but stop outside its reach
            best = min(rc, key=lambda c: abs(dist(Cell.get(c), t.cell) - (thr + 1)))
            go(m, best)
        cast_self(m, ks, SHIELD)
        if (m.life or 0) < (m.maxLife or 1) * 0.7:
            cast_self(m, ks, HEAL)


BASE = {}


def clone_turn(m, t, ks, d, thr):
    if 'str' not in BASE:
        BASE['str'] = m.strength or 0
    hurt = (m.life or 0) < (m.maxLife or 1) * P.get('heal_th', 0.6)
    if hurt:
        cast_self(m, ks, HEAL)
    hm = P.get('helmet', 'threat')
    if hm == 'always' or (hm == 'threat' and d <= thr):
        cast_self(m, ks, SHIELD)
    rc = reach(m)
    fc = fire_cells(m, t, ks, rc)
    buffed = (m.strength or 0) > BASE['str'] + 20
    buff_ready = any(k.self_ and (k.types & BUFF) and k.cd() == 0 and k.cost <= (m.tp or 0) for k in ks)
    foe_sh = (t.absoluteShield or 0) > 0 or (t.relativeShield or 0) > 0
    sync = P.get('prot', 'sync') == 'sync'
    if not sync:
        cast_self(m, ks, BUFF)
    fire = bool(fc) and (not foe_sh or buffed or P.get('into_helm', False) or (sync and buff_ready))
    if fire:
        pref = P.get('range', 3)
        go(m, min(fc, key=lambda c: (abs(dist(Cell.get(c), t.cell) - pref), rc[c])))
        if sync:
            cast_self(m, ks, BUFF)
        fire_all(m, t, ks, P.get('mix'))
        if P.get('kite'):
            try:
                m.moveAwayFrom(t)
            except Exception:
                pass
    elif fc and foe_sh:
        # its shield is up and we are unbuffed: wait out of its reach
        far = [c for c in rc if dist(Cell.get(c), t.cell) > thr]
        go(m, max(far or list(rc), key=lambda c: (-abs(dist(Cell.get(c), t.cell) - thr - 1), -rc[c])))
    else:
        try:
            m.moveToward(t.cell)
        except Exception:
            pass
    if (m.life or 0) < (m.maxLife or 1) * max(0.85, P.get('heal_th', 0.6)):
        cast_self(m, ks, HEAL)
    if hm != 'never':
        d2 = dist(m.cell, t.cell)
        if d2 <= thr:
            cast_self(m, ks, SHIELD)
