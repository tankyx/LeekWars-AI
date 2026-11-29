"""mk_r5f.py <base (r5c lineage)> <out> [NAME=value ...]: sword air swings only when they can matter.

33 round-5 fights on the warm-up 2 builds (warm-up 2 night + 20 official tests, r5c / r5k): the SCI 490 leek swung its
sword at an empty cell 381 times (227 of 479 turns; top-20 SCI leeks 1.9 swings a fight vs our 12-15). The sword's
caster buff is a raw +8% relative shield for 2 turns, so a swing only pays when an enemy can hit us before it expires;
our SCI leek often stood 17-21 cells from every enemy. It also ended 178 turns holding the sword (no TP left to take
the gun back) and paid a switch back to its gun 27 times the next turn.
AIR_REACH  air swings only when an enemy leek can reach our cell next turn: distance <= its MP + its longest item
           range + AIR_SLACK (the shield expires before anyone else arrives).
AIR_KEEP   a swing needs a TP left to re-equip the weapon we held before (never start a turn on the sword).
Both off = the base file. Switches: AIR_REACH=True AIR_SLACK=1 AIR_KEEP=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(AIR_REACH='True', AIR_SLACK='1', AIR_KEEP='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def air_swing(used):\n", '''AIR_REACH = %(AIR_REACH)s      # air swings only when an enemy leek can reach our cell next turn (the shield lasts 2 turns)
AIR_SLACK = %(AIR_SLACK)s         # ... with this many cells of slack
AIR_KEEP = %(AIR_KEEP)s       # a swing keeps a TP to take back the weapon held before


def air_threatened(cell):
    """Some enemy leek reaches `cell` next turn: its MP + its longest weapon / chip range (+ AIR_SLACK)."""
    try:
        for e in Fight.getAliveEnemies():
            if e.summoned or e.cell is None:
                continue
            r = 0
            for it_, isw in [(x, True) for x in (e.weapons or [])] + [(x, False) for x in (e.chips or [])]:
                try:
                    I_ = Item(it_, isw, e.id)
                    if I_.offensive and not I_.special:      # attacks only: teleport / inversion ranges are not hits
                        r = max(r, I_.maxr)
                except Exception:
                    pass
            mp_ = (getattr(e, 'maxMP', None) or e.mp or 0)
            if dist(cell, e.cell.id) <= mp_ + max(r, 1) + AIR_SLACK:
                return True
    except Exception:
        return True
    return False


def air_swing(used):
''' % sw)
rep("""    m = me()
    held0 = m.weapon
    tr = ''
    for w in (m.weapons or []):
        if w is None:
            continue
        it = Item(w, True, m.id)
        if not any(x[4] and x[0] in AIR_BUFFS for x in it.fx):
            continue""", """    m = me()
    held0 = m.weapon
    tr = ''
    if AIR_REACH and m.cell is not None and not air_threatened(m.cell.id):
        return ' | air: out of reach'
    for w in (m.weapons or []):
        if w is None:
            continue
        it = Item(w, True, m.id)
        if not any(x[4] and x[0] in AIR_BUFFS for x in it.fx):
            continue
        back = 1 if (AIR_KEEP and held0 is not None and held0.id != it.id) else 0""")
rep("""            if it.cost + sw > (m.tp or 0):
                break
            if tgt is None:
                tgt = air_cell(m.cell.id)""", """            if it.cost + sw + back > (m.tp or 0):
                break
            if tgt is None:
                tgt = air_cell(m.cell.id)""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
