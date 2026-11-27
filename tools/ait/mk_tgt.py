"""mk_tgt.py <base file (ait_r2f lineage)> <out file> [NAME=value ...]: free-for-all target choice.

In a free-for-all the base focuses the NEAREST enemy leek. On warm-up 1 of round 3 the fight winners aimed 72% of their
casts at the weakest enemy in reach (we: 55%) and made 4.4 kills a fight (we: 1.1); a kill gives +10 power and half of
the victim's. FFA_FOCUS=True: with no allied leek and 2+ enemy leeks, the focus is the enemy leek with the lowest
effective life (life + absolute shield, relative shield applied) among those within our walk + FFA_REACH cells,
nearest first on ties; none in reach -> the nearest, as before.
Switches: FFA_FOCUS=True FFA_REACH=10"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(FFA_FOCUS='True', FFA_REACH='10')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("def focus_enemy():\n",
    '''FFA_FOCUS = %(FFA_FOCUS)s       # free-for-all: focus the weakest enemy leek we can attack this turn, not the nearest
FFA_REACH = %(FFA_REACH)s         # our MP + this many cells = "can be attacked this turn"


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
        k = (int(eff / max(0.2, 1.0 - rel / 100.0)), d, e.id)
        if bk is None or k < bk:
            best, bk = e, k
    return best


def focus_enemy():
''' % sw)
rep('''    mine = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None]
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
''', '''    if FFA_FOCUS:
        f = ffa_focus()
        if f is not None:
            return f
    mine = [a for a in Fight.getAliveAllies() if not a.summoned and a.cell is not None]
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
''')
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
