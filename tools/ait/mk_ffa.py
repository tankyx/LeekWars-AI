"""mk_ffa.py <base file (ait_r2f lineage)> <out file> [NAME=value ...]: free-for-all scoring (AI tournament mode 3).

The base scores every plan as a duel against the focus (the nearest enemy leek). With n enemy leeks alive and no ally,
damage on one of them is shared by everyone else still alive, while our own life is ours alone. FFA=True, while n > 1:
  - leaf value = 1/n x the duel value + (1 - 1/n) x our own state after their replies, measured against the focus put
    back at full life (a yardstick that does not move with the damage we deal);
  - the terms that push us to fight (certain damage now, anti-stall, standoff, engage) are divided by n;
  - a plan that kills the focus is no longer worth a flat 1.1 on every end cell: FFA_KILL (the power a kill gives:
    +10 and half of the victim's) + 1/n + (1 - 1/n) x our own state on the end cell after what the other enemy
    leeks can do there (FFA_KILL alone if they can kill us on it).
With one enemy leek left the file plays exactly like the base.
Switches: FFA=True FFA_KILL=0.15 FFA_POW=1.0 (weight exponent: w = 1 / n ** FFA_POW)"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(FFA='True', FFA_KILL='0.15', FFA_POW='1.0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)\n",
    '''FFA = %(FFA)s             # free-for-all scoring while 2+ enemy leeks are alive and we have no allied leek
FFA_KILL = %(FFA_KILL)s        # a kill in a free-for-all: the power it gives (+10 and half of the victim's)
FFA_POW = %(FFA_POW)s          # weight of the duel against the focus = 1 / n ** FFA_POW (n = enemy leeks alive)
FFA_N = [1]            # this turn: enemy leeks alive when the free-for-all scoring is on, else 1
FFA_W = [1.0]          # this turn: weight of the duel value


def ffa_self(a, b, turn, d, los, key=None):
    """Our own state as a value: the duel model against `b` put back at full life."""
    bu = copy_side(b); bu['life'] = bu['max']
    return value(features(turn + 1, d, los, a, bu), key=key)


def ffa_kill(cx, A1, e, t):
    """Free-for-all, our plan kills the focus: the kill itself + our own state on end cell e after what the other
    enemy leeks can do to it (the dead focus at full life stands in for the next opponent)."""
    a = copy_side(A1)
    oth = others_exact(cx, A1, e) if EXACT_OTHERS else others_threat(cx, A1, e)
    cx.last_reply = min(a['life'], oth)
    a['life'] -= oth
    if a['life'] <= 0:
        return FFA_KILL
    d = 99
    for O, _ in cx.others:
        d = min(d, dist(e, O['cell']))
    return FFA_KILL + FFA_W[0] + (1.0 - FFA_W[0]) * ffa_self(a, cx.B0, t, d, True)


LAMA = [False]             # lama() once per fight, with leftover TP only (cosmetic, 1 TP)
''' % sw)
rep("    return w * v_f + (1.0 - w) * v_no\n\n\ndef end_cells(",
    "    if FFA_N[0] > 1:\n"
    "        return FFA_W[0] * (w * v_f + (1.0 - w) * v_no) + (1.0 - FFA_W[0]) * ffa_self(a, b, turn, d0, los0, ('o', d0, los0))\n"
    "    return w * v_f + (1.0 - w) * v_no\n\n\ndef end_cells(")
rep("        if B1['life'] <= 0:\n            v = 1.1\n        else:\n            if sigb[0] is None:\n",
    "        if B1['life'] <= 0:\n            v = ffa_kill(cx, A1, e, t) if FFA_N[0] > 1 else 1.1\n        else:\n            if sigb[0] is None:\n")
rep("    pr = pressure(t)\n    k_aggr = AGGR * pr * AGGRO\n",
    "    pr = pressure(t) * FFA_W[0]\n    k_aggr = AGGR * pr * AGGRO\n")
rep("                  and (not boss or is_army(x))]        # boss: graal / crystals / chests do not attack\n"
    "        best, n = choose_plan(",
    "                  and (not boss or is_army(x))]        # boss: graal / crystals / chests do not attack\n"
    "        FFA_N[0] = (1 + len(others)) if (FFA and not boss and others and len([x for x in mine if not x.summoned]) <= 1) else 1\n"
    "        FFA_W[0] = 1.0 / (FFA_N[0] ** FFA_POW)\n"
    "        best, n = choose_plan(")
rep("        k_search = cpu_ms()\n        cxl = LAST_CX\n",
    "        k_search = cpu_ms()\n        cxl = LAST_CX\n"
    "        if FFA_N[0] > 1:\n"
    "            log('V10B T%d free-for-all n %d w %.2f' % (Fight.turn, FFA_N[0], FFA_W[0]))\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
