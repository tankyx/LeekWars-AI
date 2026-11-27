"""mk_blaser.py <base (mk_support lineage)> <out> [NAME=value ...]: heal allies with laser-line weapons that heal (b_laser).

Round 4, warm-up 2 (2026-11-26): 33rd of 115 (score 0.561). In our saved round-4 fights (92 fights, 1,100 leek-fights)
heals on allies came from weapon shots 147,599, drip 62,084, antidote 53,078, regeneration 22,335: the b_laser line
(damage 50-60 x STR AND heal 50-60 x WIS on EVERY entity on the cells 2..8 of one direction, 5 TP, 3 a turn) is the
team's main heal. Ally heal per leek-fight, top-20 entries vs us: healer 887 vs 348, mage 1,158 vs 310, agility 461 vs
233. Our planner fires the b_laser only at the focus enemy (and mk_ff charged its damage on allies, not its heal).

BLASER   in the support step (before the search: worth more per TP than our attacks; after the plan: any TP left),
         each of the 4 lines from our cell is valued: on an ally (leek, turret x TUR_SUP) min(heal, missing life) -
         damage, on an enemy damage - min(heal, missing life) (summons x 0.3); a line that would kill an ally is never
         shot. Best line first, re-valued after each shot, up to the weapon's uses; the weapon switch (1 TP) counts.
         FF cost of a healing weapon (mk_ff, when present): damage minus heal on each ally it catches.
Switches: BLASER=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(BLASER='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def ally_support(pre):\n", '''BLASER = %(BLASER)s          # heal allies with a healing laser-line weapon (b_laser) shot along the best line


def heal_line_weapons(m):
    out = []
    for w in (m.weapons or []):
        if w is None:
            continue
        it = Item(w, True, m.id)
        if it.area != 2 or E_HEAL not in it.types:
            continue
        if not any(e[0] == E_HEAL and ((e[4] if e[4] is not None else 31) & T_ALLY) for e in it.effects):
            continue
        out.append(it)
    return out


def blaser_lines(m, it, ents):
    """[(value, target cell, names)] for the 4 lines from our cell; ents: cell -> (entity, is ally)."""
    wis = 1 + max(0, m.wisdom or 0) / 100.0
    st = (1 + max(0, m.strength or 0) / 100.0) * (1 + max(0, m.power or 0) / 100.0)
    H = sum(((e[1] or 0) + (e[2] or 0)) / 2.0 for e in it.effects if e[0] == E_HEAL) * wis
    D = sum(((e[1] or 0) + (e[2] or 0)) / 2.0 for e in it.effects if e[0] == E_DAMAGE) * st
    x, y = cxy(m.cell.id)
    out = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        v = 0.0; tgt = None; names = []; bad = False
        for i in range(it.minr, it.maxr + 1):
            n = Field.cellFromXY(x + dx * i, y + dy * i)
            if n is None or (it.los and n.obstacle):
                break
            if tgt is None:
                tgt = n.id
            e = ents.get(n.id)
            if e is None:
                continue
            ent, ally = e
            life = ent.life or 0; miss = max(0, (ent.maxLife or 0) - life)
            h = min(H, miss); d = min(D, life)
            w = 0.3 if ent.summoned else 1.0
            if ally:
                if d >= life:
                    bad = True; break
                v += w * (TUR_SUP if ent.id == AT[0] else 1.0) * (h - d)
            else:
                v += w * (d - h)
            names.append(('+' if ally else '-') + (ent.name or '?')[:5])
        if not bad and tgt is not None and v > 0:
            out.append((v, tgt, names))
    out.sort(key=lambda z: -z[0])
    return out


def blaser_support(m, thr, pre):
    if not BLASER:
        return ''
    tr = ''
    for it in heal_line_weapons(m):
        for _ in range(it.max_uses):
            if over(0.3):
                return tr
            ents = {}
            for a in Fight.getAliveAllies():
                if a.id != m.id and a.cell is not None and (a.life or 0) > 0:
                    ents[a.cell.id] = (a, True)
            for e in Fight.getAliveEnemies():
                if e.cell is not None and (e.life or 0) > 0:
                    ents[e.cell.id] = (e, False)
            lines = blaser_lines(m, it, ents)
            if not lines:
                break
            v, tgt, names = lines[0]
            sw_ = 0 if (m.weapon is not None and m.weapon.id == it.id) else 1
            cost = it.cost + sw_
            if cost > (m.tp or 0) or v / cost < thr:
                break
            if sw_:
                m.setWeapon(it.obj)
            r = m.useWeaponOnCell(tgt)
            tr += ' | %%s %%s>%%s %%.0f:%%s' %% ('pre' if pre else 'ally', it.name[:7], ','.join(names)[:30], v, r)
            if r is None or r <= 0:
                break
    return tr


def ally_support(pre):
''' % sw)
rep("    thr = SUP_PRE * off_rate(m) if pre else SUP_MIN\n    tr = ''; moved = False\n",
    "    thr = SUP_PRE * off_rate(m) if pre else SUP_MIN\n    tr = ''; moved = False\n"
    "    if BLASER:\n        tr += blaser_support(m, thr, pre)\n")
# the early exit when no support chip exists must not skip the laser
rep("    its = sup_items(m)\n    if not its:\n        return ''\n",
    "    its = sup_items(m)\n    if not its and not (BLASER and heal_line_weapons(m)):\n        return ''\n")
# FF (when mk_ff is in the base): a healing weapon costs its damage minus its heal on each ally
if "        tot += w * shot_dmg(it, A, f)\n" in src:
    rep("        tot += w * shot_dmg(it, A, f)\n",
        "        tot += w * max(0.0, shot_dmg(it, A, f) - shot_heal(it, A, f))\n")
    rep("def ff_cost(it, A, frm, tgt):\n", '''def shot_heal(it, A, f):
    cur = A['cur']; wis = 1 + max(0, cur.get('wisdom', 0) or 0) / 100.0
    g = 0.0
    for e in it.effects:
        if e[0] == E_HEAL and ((e[4] if e[4] is not None else 31) & T_ALLY):
            g += ((e[1] or 0) + (e[2] or 0)) / 2.0 * wis
    return g * f


def ff_cost(it, A, frm, tgt):
''')
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
