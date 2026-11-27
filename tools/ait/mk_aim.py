"""mk_aim.py <base file (ait_r3g lineage)> <out file> [NAME=value ...]: who the other leeks aim at (free-for-all).

The base counts every non-focus enemy in range of a cell as hitting it with its whole kit, x OTHERS_W (0.6). In a
crowd that makes every cell about as dangerous as the next (8 enemies "in range" = 3,000+ of threat everywhere), so
the search has no reason to step out and the flee plans never win. Measured on 86 real fights of round 3
(tools/ait/br_aim.py, 8,121 turns of other leeks): a leek hits its NEAREST enemy on 38% of its turns, the second
nearest on 13%, the third on 6%, the fourth on 3%, farther ones on 0.6%. In our 7 early deaths (5th or worse of 63
fights) we were the nearest target of 1.7 enemies on turns 1-2 and took 658 a turn; in the other 56 fights 1.1 and
about 180 - with the same number of enemies within 15 cells (3.4 against 3.3-3.7).

AIM       the threat of a non-focus enemy on a cell = its damage there x the share of turns a leek hits a target of
          that distance rank (ours among its targets, from its cell) and distance (AIM_P, measured).
AIM_RISK  the cell's threat = expected damage + AIM_RISK x its standard deviation (enemies independent): planning for
          a bad but plausible round - three enemies at 45% each are 9% to all hit.
AIM_DMG   scale of the damage estimate (1.0 = the kit model as it is).
The focus's own reply is unchanged (searched in full, counted in full).
Switches: AIM=True AIM_RISK=1.0 AIM_DMG=1.0"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(AIM='True', AIM_RISK='1.0', AIM_DMG='1.0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("def others_threat(cx, a, cell):\n",
    '''AIM = %(AIM)s             # others' threat weighted by who a leek really aims at (distance rank among its targets)
AIM_RISK = %(AIM_RISK)s         # ... + this many standard deviations of the round's damage
AIM_DMG = %(AIM_DMG)s          # ... x this scale on the kit model's damage
# share of a leek's turns that hit the target of this distance rank, by distance (86 real fights, 2026-11-25)
AIM_P = (((5, 0.42), (10, 0.45), (15, 0.36), (99, 0.07)),       # its nearest enemy
         ((5, 0.26), (10, 0.21), (15, 0.15), (99, 0.02)),       # its second nearest
         ((5, 0.19), (10, 0.12), (15, 0.06), (99, 0.004)))      # third or farther


def aim_p(cx, k, d):
    """Share of enemy k's turns that hit a target standing d cells from it: our distance rank among the leeks it
    can aim at (the focus and the other enemy leeks, from where they stand now)."""
    key = (k, d)
    p = cx.aim_c.get(key)
    if p is None:
        ds = cx.aim_d.get(k)
        if ds is None:
            oc = cx.others[k][0]['cell']
            ds = sorted([dist(oc, cx.B0['cell'])] + [dist(oc, X['cell']) for j, (X, _) in enumerate(cx.others) if j != k])
            cx.aim_d[k] = ds
        r = 0
        for x in ds:
            if x < d:
                r += 1
            else:
                break
        row = AIM_P[min(r, 2)]
        p = row[-1][1]
        for lim, q in row:
            if d <= lim:
                p = q
                break
        cx.aim_c[key] = p
    return p


def others_threat(cx, a, cell):
''' % sw)
rep("    tot = 0.0\n    ab, rl = int(a['abs']), int(a['rel'])\n    for k, (O, offs) in enumerate(cx.others):\n        d = dist(O['cell'], cell)\n",
    "    tot = 0.0; var = 0.0\n    ab, rl = int(a['abs']), int(a['rel'])\n    for k, (O, offs) in enumerate(cx.others):\n        d = dist(O['cell'], cell)\n")
rep("            cx.oth[key] = v\n        tot += v\n    return OTHERS_W * tot\n",
    "            cx.oth[key] = v\n"
    "        if AIM:\n"
    "            if v > 0:\n"
    "                p = aim_p(cx, k, d)\n"
    "                tot += p * v; var += p * (1.0 - p) * v * v\n"
    "        else:\n"
    "            tot += v\n"
    "    if AIM:\n"
    "        return AIM_DMG * (tot + AIM_RISK * var ** 0.5)\n"
    "    return OTHERS_W * tot\n")
rep('''    per = []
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
''', '''    per = []
    for k in range(len(cx.others)):
        d_k = dist(cx.others[k][0]['cell'], cell)
        g = other_crude(cx, a, k, d_k, ab, rl)
        if g > 0:
            p = aim_p(cx, k, d_k) if AIM else 1.0
            per.append((-g * p, k, g, p))
    per.sort()
    tot = 0.0; var = 0.0; n = 0
    for ngp, k, g, p in per:
        if n < EXACT_OTHERS and not over(0.9):
            cxo = cx.ocx.get(k)
            if cxo is None:
                cxo = cx.ocx[k] = Ctx(cx.A0, cx.others[k][0])
            a2, b2, ec2 = enemy_reply(cxo, a, cxo.B0, cell)
            x = max(0.0, a['life'] - a2['life']); n += 1; cx.n_exact += 1
        else:
            x = g
        tot += p * x; var += p * (1.0 - p) * x * x
    v = (AIM_DMG * (tot + AIM_RISK * var ** 0.5)) if AIM else OTHERS_W * tot
    cx.oex[ck] = v
''')
rep("        self.others = []       # (snapshot, offensive items) of the non-focus enemy leeks\n",
    "        self.others = []       # (snapshot, offensive items) of the non-focus enemy leeks\n"
    "        self.aim_d = {}        # AIM: enemy index -> sorted distances from it to the other leeks it can aim at\n"
    "        self.aim_c = {}        # AIM: (enemy index, distance) -> share of its turns that hit a target there\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
