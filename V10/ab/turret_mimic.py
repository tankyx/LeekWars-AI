# Stand-in for the tournament's default turret AI (round 4, 2026-11-26), for server rig A/Bs only: in test scenarios
# a turret with no AI does nothing, while real tournament turrets cast (19 real fights: slow_down 1013, venom 694,
# shock 684, wall 519, shield 428, thorn 350, motivation 326, cure 223 casts). Simple priorities: TP buff, heal when
# hurt, shields when an enemy is close, then attacks on the nearest enemy, repeated while TP lasts.
def _ok(r):
    return r is not None and r > 0


def _chips(m):
    out = {}
    for c in (m.chips or []):
        if c is not None:
            out[c.name] = c
    return out


def _try(m, c, t):
    try:
        if c is None or (c.currentCooldown or 0) > 0 or (c.cost or 99) > (m.tp or 0):
            return False
        if not m.canUseChip(c, t):
            return False
        return _ok(m.useChip(c, t))
    except Exception:
        return False


def turn():
    m = Fight.me
    ch = _chips(m)
    foes = [e for e in Fight.getAliveEnemies() if e.cell is not None and (e.life or 0) > 0]
    if not foes:
        return
    foes.sort(key=lambda e: (m.distance(e) or 99, e.life or 0))
    near = (m.distance(foes[0]) or 99) <= 10
    _try(m, ch.get('motivation'), m)
    if (m.life or 0) < 0.8 * (m.maxLife or 1):
        _try(m, ch.get('cure'), m)
    if near:
        for n in ('wall', 'shield', 'thorn'):
            _try(m, ch.get(n), m)
    for _ in range(6):
        done = False
        for n in ('venom', 'shock', 'slow_down'):
            for e in foes:
                if _try(m, ch.get(n), e):
                    done = True
                    break
        if not done:
            break

