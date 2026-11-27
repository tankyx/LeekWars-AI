"""mk_reply.py <base (tournament-chain lineage: lad_*_so / ait_r5*)> <out> [NAME=value ...]: enemy reply model fixes.

Fight 54990878 (2026-11-27, Zoulman vs JeanJeanMoulin): T4 predicted reply 1,740, real 2,920 (dead from ~2,920).
REPLY_KILL  the reply model has a damaged enemy cast its ready heals first with the TP it would attack with
            (regeneration ~3,300 at WIS 560: 8 TP = 1.6 rhino shots gone); it attacked and killed us. Now the reply
            is searched both ways and the no-heal attack is taken when it kills us (a rational enemy finishes us).
            Second live loss to this rule (54907753: predicted 201, took 2,348).
REPLY_INV   enemy inversion (a movement chip, so 'special' and out of the reply items) also puts 20% vulnerability
            on us; now a reply may open with a ready enemy inversion in range (its TP off the attack, its
            vulnerability applied before the attack; the swap keeps the distance, so the attack geometry holds).
Both off = the base file's behaviour exactly.
Switches: REPLY_KILL=True REPLY_INV=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(REPLY_KILL='True', REPLY_INV='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("REPLY_LOG = False", "REPLY_KILL = %(REPLY_KILL)s   # damaged enemy: no heal-first when its full attack kills us (fight 54990878)\n"
    "REPLY_INV = %(REPLY_INV)s    # a ready enemy inversion may open its reply (+vulnerability on us)\n"
    "REPLY_LOG = False" % sw)
rep("        self.b_tele_r = max([it.maxr for it in self.b_tele] + [0])\n",
    "        self.b_tele_r = max([it.maxr for it in self.b_tele] + [0])\n"
    "        self.b_inv = [it for it in B0['items'] if E_PERMUT in it.types and E_VULN in it.types\n"
    "                      and it.current_cooldown() <= 1] if REPLY_INV else []\n")

OLD_HEAL = """    uh = bool(b.get('unheal'))
    if not uh:
        for amt, cost in cx.b_heals:
            missing = b['max'] - b['life']
            if missing <= 0.5 * amt or cost > tp:
                continue
            b['life'] += min(amt, missing); tp -= cost
    b['unheal'] = False
    amp = bool(b.get('amputated'))  # our glowing saber: their weapon is dropped for this whole reply
    b['amputated'] = False
    b['cur']['strength'] -= d_str
"""
NEW_HEAL = """    uh = bool(b.get('unheal'))
    b_nh = None; tp_nh = tp
    if not uh:
        for amt, cost in cx.b_heals:
            missing = b['max'] - b['life']
            if missing <= 0.5 * amt or cost > tp:
                continue
            if REPLY_KILL and b_nh is None:
                b_nh = copy_side(b)         # their state before the heals (REPLY_KILL)
            b['life'] += min(amt, missing); tp -= cost
    b['unheal'] = False
    amp = bool(b.get('amputated'))  # our glowing saber: their weapon is dropped for this whole reply
    b['amputated'] = False
    b['cur']['strength'] -= d_str
    if b_nh is not None and tp < tp_nh:
        b_nh['unheal'] = False; b_nh['amputated'] = False; b_nh['cur']['strength'] -= d_str
    else:
        b_nh = None
"""
rep(OLD_HEAL, NEW_HEAL)

i0 = src.index("    ret = int(a['groups'].get('dmg_return', 0))\n    key = (our_cell, tp, mp, int(d_str), ret,")
i1 = src.index("    ec, acts, f = rep\n", i0)
OLD_SEARCH = src[i0:i1 + len("    ec, acts, f = rep\n")]
body = src[i0:i1]
assert body.count("        best = (0.0, B0['cell'], [], 1.0)       # (net, enemy cell, items, area factor)\n") == 1
assert body.count("        rep = (best[1], best[2], best[3])\n") == 1
assert body.count("        for sig, ec, acts, f in enemy_options(cx, our_cell, tp, mp, amp):\n") == 1
NEW_SEARCH = """    ret = int(a['groups'].get('dmg_return', 0))      # REPLY_LOG line below
    rep = _reply_best(cx, a, b, our_cell, tp, mp, d_str, uh, amp)
    if b_nh is not None:
        # REPLY_KILL: the same search without the heals; taken when that attack kills us
        rep2 = _reply_best(cx, a, b_nh, our_cell, tp_nh, mp, d_str, uh, amp)
        if rep2[1] and _reply_kills(a, b_nh, rep2):
            rep = rep2; b = b_nh; tp = tp_nh
    ec, acts, f, pre = rep
"""
src = src.replace(OLD_SEARCH, NEW_SEARCH)

# the search, moved to a function (same code; REPLY_INV adds openers)
fn = body.replace("    ret = int(a['groups']", "    B0 = cx.B0\n    ret = int(a['groups']", 1)
fn = fn.replace("        best = (0.0, B0['cell'], [], 1.0)       # (net, enemy cell, items, area factor)\n",
                "        best = (0.0, B0['cell'], [], 1.0, None)       # (net, enemy cell, items, area factor, opener)\n")
fn = fn.replace("        rep = (best[1], best[2], best[3])\n", "        rep = (best[1], best[2], best[3], best[4])\n")
# loop over openers: None (as before), then each ready enemy inversion
lo = fn.index("        for sig, ec, acts, f in enemy_options(cx, our_cell, tp, mp, amp):\n")
hi = fn.index("        rep = (best[1], best[2], best[3], best[4])\n")
loop = fn[lo:hi]
assert loop.count("            nk = (sig, sab)\n") == 1
assert loop.count("                for it in acts:\n") == 1
assert loop.count("                best = (net, ec, acts, f)\n") == 1
loop = loop.replace("        for sig, ec, acts, f in enemy_options(cx, our_cell, tp, mp, amp):\n",
                    "        for sig, ec, acts, f in enemy_options(cx, our_cell, tp_, mp, amp):\n"
                    "            if pre is not None and not (pre.minr <= dist(ec, our_cell) <= pre.maxr):\n"
                    "                continue\n")
loop = loop.replace("            nk = (sig, sab)\n", "            nk = (sig, sab) if pre is None else (sig, sab, pre.id)\n")
loop = loop.replace("                for it in acts:\n", "                if pre is not None:\n"
                    "                    apply_item(pre, tb, ta, ts)\n                for it in acts:\n")
loop = loop.replace("                best = (net, ec, acts, f)\n", "                best = (net, ec, acts, f, pre)\n")
loop = '\n'.join(('    ' + l) if l else l for l in loop.split('\n'))
loop = ("        pres = [(None, tp)] + [(iv, tp - iv.cost) for iv in getattr(cx, 'b_inv', []) if iv.cost < tp]\n"
        "        for pre, tp_ in pres:\n" + loop)
fn = fn[:lo] + loop.rstrip(' ') + fn[hi:]
fn = fn.replace("    ec, acts, f = rep\n", "")
FUNC = '''def _reply_kills(a, b, rep):
    """REPLY_KILL: does this reply (cell, items, area factor, opener) take our last HP? (applied to copies)"""
    ta = copy_side(a); tb = copy_side(b); ts = {'tp': 0, 'mp': 0}
    if rep[3] is not None:
        apply_item(rep[3], tb, ta, ts)
    for it in rep[1]:
        if it.offensive:
            apply_item(it, tb, ta, ts, rep[2])
    return ta['life'] <= 0


def _reply_best(cx, a, b, our_cell, tp, mp, d_str, uh, amp):
    """The enemy's best reply on our state `a` from theirs `b` with `tp` / `mp`: (cell, items, area factor,
    opener or None), cached per situation."""
''' + fn + "    return rep\n\n\n"
rep("def enemy_reply(cx, A1, B1, our_cell):\n", FUNC + "def enemy_reply(cx, A1, B1, our_cell):\n")
rep("""    s = {'tp': 0, 'mp': 0}
    for it in acts:
        if it.offensive:
            apply_item(it, b, a, s, f)
        else:
            apply_item(it, b, b, s)
    b['cell'] = ec
    b['used'] = frozenset(it.id for it in acts)
""", """    s = {'tp': 0, 'mp': 0}
    if pre is not None:
        apply_item(pre, b, a, s)
    for it in acts:
        if it.offensive:
            apply_item(it, b, a, s, f)
        else:
            apply_item(it, b, b, s)
    b['cell'] = ec
    b['used'] = frozenset([it.id for it in acts] + ([pre.id] if pre is not None else []))
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
