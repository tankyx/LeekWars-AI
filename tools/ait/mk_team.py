"""mk_team.py <base (mk_wide with MULTI_TARGET>0, + mk_air)> <out> [MT_KILL=True ALLY_HEAL=True]: team play found in the
top-10 comparison (28 real 8 v 8 fights): they finish 1.24 enemy leeks a fight (we 0.82) and heal allies (we never do).

MT_KILL    the full search on other enemy leeks only runs for leeks we might kill this turn (lowest life first), and a
           target only replaces the focus when its best plan kills and the focus plan does not.
ALLY_HEAL  TP still left after the plan: heal / vitality chips that land on allies (remission, loam) go to the ally that
           needs them most (leeks before summons), before the air swings."""
import os
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(MT_KILL='True', ALLY_HEAL='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("MT_COST = ", "MT_KILL = %s          # other targets: only to finish a leek the focus plan does not kill\nMT_COST = " % sw['MT_KILL'])
rep("    if cx0 is None or best[1] is None or ops() + MT_COST > OPS_STOP:\n        return best, n, enemy, B, others, ''\n",
    "    if cx0 is None or best[1] is None or ops() + MT_COST > OPS_STOP or (MT_KILL and best[0] >= 1.1):\n        return best, n, enemy, B, others, ''\n")
rep("        if d > m.mp + maxr or O.get('invincible'):\n            continue\n",
    "        if d > m.mp + maxr or O.get('invincible'):\n            continue\n"
    "        if MT_KILL and O['life'] > 1.3 * cx0.kill_dmg:\n            continue                 # out of one turn's damage\n")
rep("    cands.sort(key=lambda x: (x[0], x[1]))\n", "    cands.sort(key=lambda x: ((x[2]['life'], x[1]) if MT_KILL else (x[0], x[1])))\n")
rep("        if g > chosen[0] + MT_MIN_GAIN:\n", "        if ((b2[0] >= 1.1 and chosen[1][0] < 1.1) if MT_KILL else (g > chosen[0] + MT_MIN_GAIN)):\n")
rep("AIR_SWING = True\n", '''ALLY_HEAL = %s


def ally_support():
    """TP still left: heal / vitality chips that land on allies, on the ally that needs them most. Returns the trace."""
    m = me(); tr = ''
    if m.cell is None:
        return ''
    allies = [a for a in Fight.getAliveAllies() if a.id != m.id and a.cell is not None and (a.life or 0) > 0]
    if not allies:
        return ''
    wis = 1 + max(0, m.wisdom or 0) / 100.0
    for ch in (m.chips or []):
        if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):
            continue
        it = Item(ch, False, m.id)
        if not it.types or not it.types <= {E_HEAL, E_VITALITY}:
            continue
        heal_only = E_VITALITY not in it.types
        cands = []
        for a in allies:
            amt = 0.0
            for e in it.effects:
                g = e[4] if e[4] is not None else 31
                if (g & T_ALLY) and (g & (T_SUMMON if a.summoned else T_LEEK)):
                    amt += ((e[1] or 0) + (e[2] or 0)) / 2.0 * wis
            if amt <= 0:
                continue
            missing = (a.maxLife or 0) - (a.life or 0)
            if heal_only and missing < 0.6 * amt:
                continue
            sc = min(amt, missing) if heal_only else amt + 0.2 * missing
            if not a.summoned:
                sc *= 1.5
            cands.append((-sc, a.id, a))
        cands.sort(key=lambda x: (x[0], x[1]))
        for _, _, a in cands[:4]:
            try:
                if m.canUseChip(ch, a) and ok(m.useChip(ch, a)):
                    tr += ' | ally: %%s>%%s' %% ((ch.name or '?')[:6], (a.name or '?')[:6])
                    break
            except Exception:
                break
    return tr


AIR_SWING = True
''' % sw['ALLY_HEAL'])
rep("        if AIR_SWING:\n            try:\n                tr += air_swing(plan_uses(plan))\n",
    "        if ALLY_HEAL:\n            try:\n                tr += ally_support()\n            except Exception as ex:\n"
    "                log('V10 ally error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "        if AIR_SWING:\n            try:\n                tr += air_swing(plan_uses(plan))\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
