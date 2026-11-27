"""mk_chest.py <base (mk_ff lineage)> <out> [NAME=value ...]: chest hunts (garden, fight type 6), 2026-11-26.

A chest hunt is a free-for-all of ~19 leeks plus wood (2,000 life) and iron (5,000 life) chests on team 20; a chest
drops resources (the ones the market does not sell) to the leek that breaks it. In the hunt checked (54955426)
Kirby54 dealt 13,645 to leeks and nothing to chests. Owner 2026-11-26: "Go after the chests".

CHEST_W   a chest's focus score (effective life, lower = chosen) is divided by this, in the free-for-all focus (weakest
          in reach) and in the team focus; with no target in reach, the nearest chest is the focus (walk to it).
Switches: CHEST_W=4.0"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(CHEST_W='4.0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def main_enemy():\n", '''CHEST_W = %(CHEST_W)s          # chest hunts: a chest's focus score / this (0 = chests are ordinary enemies)


def is_chest(e):
    try:
        return type(e).__name__ == 'Chest'
    except Exception:
        return False


def main_enemy():
''' % sw)
# nearest enemy fallback: the nearest chest first
rep('''    best = None; bd = 9999
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned]
''', '''    best = None; bd = 9999
    foes = [e for e in Fight.getAliveEnemies() if not e.summoned]
    if CHEST_W:
        ch = [e for e in foes if is_chest(e) and e.cell is not None and (e.life or 0) > 0]
        if ch:
            foes = ch
''')
# free-for-all focus: chests count CHEST_W times weaker
rep('''        eff = (e.life or 0) + (e.absoluteShield or 0)
        rel = min(max(e.relativeShield or 0, 0), 80)
        k = (int(eff / max(0.2, 1.0 - rel / 100.0)), d, e.id)
''', '''        eff = (e.life or 0) + (e.absoluteShield or 0)
        rel = min(max(e.relativeShield or 0, 0), 80)
        if CHEST_W and is_chest(e):
            eff /= CHEST_W
        k = (int(eff / max(0.2, 1.0 - rel / 100.0)), d, e.id)
''')
rep('''        if e.id == ET[0]:
            sc /= turret_w()
''', '''        if e.id == ET[0]:
            sc /= turret_w()
        elif CHEST_W and is_chest(e):
            sc /= CHEST_W
''')
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
