"""mk_exact.py <base (wide-refactored)> <out> [EXACT_OTHERS=2]: exact replies for the nearest non-focus enemy leeks.

Team fights: 58% of the damage we take comes from enemy leeks other than the focus (28 real 8 v 8 fights), and those were
a range-only guess (full burst if within MP + max range, line of sight / launch line / min range ignored). The EXACT_OTHERS
enemies with the largest guess on a cell now get the same reply search as the focus (their walk, every item's range, launch
line and line of sight, splash shots) - about 30k operations per enemy and end cell, which is what the spare budget pays for.
Weights are unchanged (x OTHERS_W), so the stance stays as cautious as before; only the facts get exact."""
import os
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(EXACT_OTHERS='2')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


# reply caches are keyed by geometry: with several enemies searched in a turn they must also carry the enemy
rep("tag=('enemy', amp))", "tag=('enemy', amp, cx.B0['id']))", 4)
rep("'raw', 'esplash')", "'raw', ('esplash', cx.B0['id']))", 2)
rep("def enemy_options(cx, our_cell, tp, mp, amp=False):\n", '''EXACT_OTHERS = %s      # non-focus enemy leeks whose reply on a cell is searched exactly (0 = range-only guess for all, live)


def other_crude(cx, a, k, d, ab, rl):
    """Range-only guess for other enemy k at distance d (the per-enemy part of others_threat)."""
    key = (k, d, ab, rl)
    v = cx.oth.get(key)
    if v is None:
        O, offs = cx.others[k]
        dk = (k, ab, rl)
        dm = cx.oth_dm.get(dk)
        if dm is None:
            dm = {}
            for it in offs:
                ta = copy_side(a); to = copy_side(O)
                hit = apply_item(it, to, ta, {'tp': 0, 'mp': 0})
                dm[it.id] = hit + max(0.0, ta['groups'].get('poison', 0) - a['groups'].get('poison', 0))
            cx.oth_dm[dk] = dm
        v = 0.0; tp = O['tp_live']; mp = O['mp_live']
        for it in sorted([i for i in offs if d <= mp + i.maxr and dm.get(i.id, 0) > 0],
                         key=lambda i: -dm[i.id] / max(1, i.cost)):
            n = 0
            while n < it.max_uses and it.cost <= tp and (n == 0 or it.weapon or it.cooldown == 0):
                v += dm[it.id]; tp -= it.cost; n += 1
        cx.oth[key] = v
    return v


def others_exact(cx, a, cell):
    """others_threat with the EXACT_OTHERS most threatening enemies on `cell` searched exactly (x OTHERS_W)."""
    if not cx.others:
        return 0.0
    ab, rl = int(a['abs']), int(a['rel'])
    ck = (cell, ab, rl, int(a['life'] // 100))
    v = cx.oex.get(ck)
    if v is not None:
        return v
    per = []
    for k in range(len(cx.others)):
        g = other_crude(cx, a, k, dist(cx.others[k][0]['cell'], cell), ab, rl)
        if g > 0:
            per.append((-g, k))
    per.sort()
    tot = 0.0; n = 0
    for ng, k in per:
        if n < EXACT_OTHERS and not over(0.9):
            cxo = cx.ocx.get(k)
            if cxo is None:
                cxo = cx.ocx[k] = Ctx(cx.A0, cx.others[k][0])
            a2, b2, ec2 = enemy_reply(cxo, a, cxo.B0, cell)
            tot += max(0.0, a['life'] - a2['life']); n += 1; cx.n_exact += 1
        else:
            tot -= ng
    v = OTHERS_W * tot
    cx.oex[ck] = v
    return v


def enemy_options(cx, our_cell, tp, mp, amp=False):
''' % sw['EXACT_OTHERS'])
rep("        self.n_wide = 0                   # end cells scored by the wide pass\n",
    "        self.n_wide = 0                   # end cells scored by the wide pass\n"
    "        self.oex = {}                     # EXACT_OTHERS: (cell, our shields, life band) -> threat\n"
    "        self.ocx = {}                     # EXACT_OTHERS: other enemy index -> its own reply context\n"
    "        self.n_exact = 0\n")
rep("    oth = others_threat(cx, A1, our_cell)\n", "    oth = others_exact(cx, A1, our_cell) if EXACT_OTHERS else others_threat(cx, A1, our_cell)\n")
rep("        k_search = cpu_ms()\n        cxl = LAST_CX\n",
    "        k_search = cpu_ms()\n        cxl = LAST_CX\n"
    "        if cxl is not None and cxl.n_exact:\n"
    "            log('V10E T%d stop %d exact replies %d on %d enemies, %d cells' % (Fight.turn, OPS_STOP, cxl.n_exact, len(cxl.ocx), len(cxl.oex)))\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
