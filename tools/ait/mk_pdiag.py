"""mk_pdiag.py <base> <out>: diagnostic build - logs per turn the scored plans (best end cell of each) with their value,
leaf value (P(win) after the enemy reply), damage dealt, predicted reply. Line: V10PD T<turn> n_sim <simulated plans>
n_scored <plans with a scored end> | v/leaf/dealt/reply desc ; ... (top PD_TOP by value). Not for live use."""
import sys, ast
src = open(sys.argv[1]).read()


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("""        # certain damage now is worth more than the model's uncertain future; lasting damage
""", """        lv_ = v
        # certain damage now is worth more than the model's uncertain future; lasting damage
""")
rep("""        acc[1] += 1
        if dealt > 0:
            cx.n_atk += 1""", """        acc[1] += 1
        o_ = PD.get(id(plan))
        if o_ is None or v > o_[0]:
            PD[id(plan)] = (v, lv_, dealt, cx.last_reply, plan, e, c1)
        if dealt > 0:
            cx.n_atk += 1""")
rep("""    acc = [best, evaluated]
""", """    acc = [best, evaluated]
    PD.clear()
""")
rep("""    return acc[0], acc[1]


# ---- 80_boss""", """    try:
        top = sorted(PD.values(), key=lambda x: -x[0])[:PD_TOP]
        log('V10PD T%d n_sim %d n_scored %d | %s' % (Fight.turn, len(order), len(PD), ' ; '.join(
            '%.3f/%.3f/%.0f/%.0f %s' % (x[0], x[1], x[2], x[3], ' '.join((s[0] == 'move' and 'M%d' % s[1]) or s[1].name[:6] for s in x[4]) + (' M%d' % x[5] if x[5] != x[6] else ''))
            for x in top)))
    except Exception as ex:
        log('V10PD error ' + str(ex)[:100])
    return acc[0], acc[1]


# ---- 80_boss""")
rep("""def enemy_reply(cx, A1, B1, our_cell):
""", """PD = {}
PD_TOP = 8


def enemy_reply(cx, A1, B1, our_cell):
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2])
