"""mk_mage.py <base (mk_r4y lineage)> <out> [NAME=value ...]: the mage of round 4 plays like the top-20 mages (2026-11-26).

Per mage leek-fight (all saved round-4 fights), top-20 entries vs us: axe 8.2 vs 15.6 casts, grapple 3.0 vs 9.4,
laser 5.3 vs 1.3, b_laser 4.6 vs 0.6, drip 5.0 casts with 696 healed on allies / 119 on self vs 3.6 with 96 / 391.
Our mage grapples an enemy next to itself and swings the axe (694 life: 2,400 damage taken a fight vs 1,739); top
mages shoot lines from range and drip their teammates. Ours drips itself: the planner casts drip on our cell
(CHIP_AIM counts the caster 1.0, an ally 0.5, whatever their missing life) before the support step sees it.

GRAP_MIN_D  the grapple opener only pulls the focus to a cell at least this far from us (2: the follow-up is a ranged
            shot, never a melee swing next to the pulled enemy).
DRIP_FIRST  an area heal (drip) leaves the planner's self chips (plan prefixes and the leftover spender) whenever an
            ally within DRIP_NEAR cells misses more life than we do: the support step aims it at the allies.
Switches: GRAP_MIN_D=2 DRIP_FIRST=True DRIP_NEAR=8"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(GRAP_MIN_D='2', DRIP_FIRST='True', DRIP_NEAR='8')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def choose_plan(A, B, cell0, tp0, mp0, weapon0, items, bulbs=None, others=None):\n", '''GRAP_MIN_D = %(GRAP_MIN_D)s          # grapple opener: the pulled focus lands at least this far from us
DRIP_FIRST = %(DRIP_FIRST)s       # area heals go to allies who miss more life than we do (support step), not on our cell
DRIP_NEAR = %(DRIP_NEAR)s           # ... allies within this many cells


def drip_for_allies():
    """True when an allied entity within DRIP_NEAR cells misses more life than we do."""
    if not DRIP_FIRST:
        return False
    try:
        m = me()
        own = (m.maxLife or 0) - (m.life or 0)
        for a in Fight.getAliveAllies():
            if a.id == m.id or a.cell is None or (a.life or 0) <= 0:
                continue
            if dist(m.cell.id, a.cell.id) <= DRIP_NEAR and (a.maxLife or 0) - (a.life or 0) > own:
                return True
    except Exception:
        return False
    return False


def area_heal(it):
    return E_HEAL in it.types and it.area not in (1, 2, 13)


def choose_plan(A, B, cell0, tp0, mp0, weapon0, items, bulbs=None, others=None):
''' % sw)
rep("    selfish = [it for it in ready_self if useful_now(it, A, B, cx) and (not CHIP_AIM or aim_ok(it, cell0))]\n",
    "    selfish = [it for it in ready_self if useful_now(it, A, B, cx) and (not CHIP_AIM or aim_ok(it, cell0))]\n"
    "    if DRIP_FIRST and any(area_heal(it) for it in selfish) and drip_for_allies():\n"
    "        selfish = [it for it in selfish if not area_heal(it)]\n")
rep("                for aim in aims[:4]:\n",
    "                for aim in [x for i_, x in enumerate(aims) if i_ + 1 >= GRAP_MIN_D][:4]:\n")
rep('''    for it in (amp_first([i for i in items if i.self_cast and not i.special]) if SELF_ORDER else [i for i in items if i.self_cast and not i.special]):
        if not it.fx_self:
            continue                    # lands on summons only
''', '''    drip_skip = DRIP_FIRST and drip_for_allies()
    for it in (amp_first([i for i in items if i.self_cast and not i.special]) if SELF_ORDER else [i for i in items if i.self_cast and not i.special]):
        if not it.fx_self:
            continue                    # lands on summons only
        if drip_skip and area_heal(it):
            continue                    # DRIP_FIRST: the support step aims it at the allies
''')
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
