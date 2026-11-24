"""mk_air.py <base file> <out file>: + air swings with the TP left at the end of the turn.

A weapon whose buff is flagged on-caster (broadsword: +40 STR for 2 turns, stacking; sword: 8% raw shield for 2 turns,
stacking) gives that buff whatever it hits, an empty cell included. Kit audit 2026-11-24: the other AIs of round 2 swing
theirs 2.2-2.4 times a fight, we never did. The previous weapon is taken back when a TP is left for it."""
import os
import sys, ast
src = open(sys.argv[1]).read()


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:70])
    src = src.replace(a, b)


rep("LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)\n",
    '''AIR_SWING = True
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


LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)
''')
rep("        if not sm_first:\n            tr += summon_try(tgt)\n",
    "        if not sm_first:\n            tr += summon_try(tgt)\n"
    "        if AIR_SWING:\n"
    "            try:\n"
    "                tr += air_swing(plan_uses(plan))\n"
    "            except Exception as ex:\n"
    "                log('V10 air error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src))
