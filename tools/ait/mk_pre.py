"""mk_pre.py <base (V10 ait lineage)> <out> [NAME=value ...]: every heal / shield / buff opener combination in the planner.

Round 6 (level 10, 11 TP: helmet 3 + protein 3 + machine gun 4 = the top AIs' turn): choose_plan's self-cast prefixes
were [], buffs, each buff, heal (+wisdom amp), heal + buffs, shields - never shield + heal or shield + buff - and the
prefix loop ran prefix by prefix with an ops cut at over(0.5), so the shield group (last) was the first one dropped
on a busy turn. The helmet then only came from spend_leftover after the plan. r6p fight 55081447 T9: 80 HP, reply 80
predicted, helmet ready since T8, plan 'ice ice pebble' (9 damage into their helmet); dead next turn.
PRE_COMBO  add every subset of (buffs, best heal, best shield) that fits our TP (heal, shield, then buffs)
PRE_ROUND  generate cell by cell (every opener at a cell before the next cell): the ops cut drops far cells, not openers
Both False = the base file."""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(PRE_COMBO='True', PRE_ROUND='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("""def choose_plan(A, B, cell0, tp0, mp0, weapon0, items, bulbs=None, others=None):
""", """PRE_COMBO = %(PRE_COMBO)s    # every subset of (buffs, best heal, best shield) as a plan opener (mk_pre.py)
PRE_ROUND = %(PRE_ROUND)s    # plans cell by cell, every opener at a cell first: the ops cut drops far cells, not openers


def choose_plan(A, B, cell0, tp0, mp0, weapon0, items, bulbs=None, others=None):
""" % sw)
rep("""    if shields:
        sh = [it for it in shields if it not in res_amp]
        prefixes.append([('use', it, cell0) for it in ((res_amp + sh[:1]) if res_amp else sh[:2])])
    # net TP: a TP buff in the prefix pays its TP back before the attack is packed
""", """    if shields:
        sh = [it for it in shields if it not in res_amp]
        prefixes.append([('use', it, cell0) for it in ((res_amp + sh[:1]) if res_amp else sh[:2])])
    if PRE_COMBO:
        sh1 = [it for it in shields if it not in res_amp][:1]
        parts = [p for p in (best_heal, sh1, buffs) if p]
        seen_p = set(tuple(sorted(st[1].id for st in pre)) for pre in prefixes)
        for mask in range(1, 1 << len(parts)):
            its = []
            for i, p in enumerate(parts):
                if (mask >> i) & 1:
                    its += [it for it in p if it not in its]
            kp = tuple(sorted(it.id for it in its))
            if kp in seen_p or sum(it.cost for it in its) > tp0:
                continue
            seen_p.add(kp)
            prefixes.append([('use', it, cell0) for it in its])
    # net TP: a TP buff in the prefix pays its TP back before the attack is packed
""")
OLD = """    for gi, pre in enumerate(prefixes):
        pre_cost = pre_costs[gi]
        for c in cells:
            if over(0.5):
                break
            for key in ('ratio', 'raw', 'weapons', 'dp'):"""
NEW = """    order_pc = ([(gi, c) for c in cells for gi in range(len(prefixes))] if PRE_ROUND
                else [(gi, c) for gi in range(len(prefixes)) for c in cells])
    for gi, c in order_pc:
        pre = prefixes[gi]
        pre_cost = pre_costs[gi]
        if True:
            if over(0.5):
                break
            for key in ('ratio', 'raw', 'weapons', 'dp'):"""
rep(OLD, NEW)
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
