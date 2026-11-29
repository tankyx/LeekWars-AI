"""mk_race.py <base (V10 ait lineage)> <out> [NAME=value ...]: a life-aware leaf for leeks the value net was not trained on.

Round 6 (level 10, 207 life): the net (trained on level-300 ladder fights) barely sees life - fight 55042875 T5: 158 vs
58 HP taken on 207 HP moved the leaf 0.446 vs 0.523 - and a 150-line bot (V10/ab/pool_bot.py turtle: heal < 75%,
shield when threatened, rush, fire everything) plays even with r6k (10-0-10, tools/ait/pool.py).
RACE_W   below RACE_LVL the leaf = (1 - RACE_W) x net + RACE_W x race, race = P(win) from the turns each side needs
         to kill the other: life / the other side's kit damage per turn (kit_of: best direct + nova + half the poison
         a turn), the side to act gets RACE_FIRST turns of edge; sigmoid(RACE_K x ln(their turns / ours)).
Results on r6k (tools/ait/pool.py, round 6 template, 0 errors / cuts), 11-29 01:30-02:10 UTC:
  r6r8 (0.8): bots idle 1.00 buffer 0.97 rusher 0.81 sniper 1.00 kiter 0.91 turtle 26-0-22; vs r6k 27-2-19 / 48,
              vs r6j 15-1-16, vs r5g2 15-3-14 / 32.
  r6r10 (1.0): bots idle 1.00 buffer 1.00 rusher 0.91 sniper 0.88 kiter 1.00 turtle 19-0-13; vs r6k 19-1-12 / 32,
              vs r6j 16-6-26 / 48, vs r5g2 18-3-11 / 32.
  r6k: bots ~0.85 (turtle 7-0-9), vs r5g2 0.70 / 64, vs r6j 0.445 / 64. Not transitive: the race leaf beats r6k and the
  bots but loses ground to r5g2 / r6j - NOT adopted for the round 6 official night (r6k stays).
Off (RACE_W=0) = the base file."""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(RACE_W='0.5', RACE_K='3.0', RACE_FIRST='0.5', RACE_LVL='200')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


rep("""def _leaf(cx, A1, B1, our_cell, turn, real=None):
""", """RACE_W = %(RACE_W)s       # leaf weight of the life race below RACE_LVL (the net was trained at level 300)
RACE_K = %(RACE_K)s
RACE_FIRST = %(RACE_FIRST)s   # turns of edge for the side to act
RACE_LVL = %(RACE_LVL)s


def race(A, B):
    # P(win) of A (to act) from turns-to-kill: B's life over A's kit damage a turn and the reverse
    pa = max(1.0, A['kit'][1] + A['kit'][2] + 0.5 * A['kit'][3])
    pb = max(1.0, B['kit'][1] + B['kit'][2] + 0.5 * B['kit'][3])
    ta = max(0.05, B['life']) / pa
    tb = max(0.05, A['life']) / pb + RACE_FIRST
    z = RACE_K * math.log(tb / ta)
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def vmix(v, A, B):
    if RACE_W and (A.get('level') or 0) < RACE_LVL:
        return (1.0 - RACE_W) * v + RACE_W * race(A, B)
    return v


def _leaf(cx, A1, B1, our_cell, turn, real=None):
""" % sw)
rep("""    v_no = value(features(turn + 1, d0, los0, a, b), key=('o', d0, los0))
""", """    v_no = vmix(value(features(turn + 1, d0, los0, a, b), key=('o', d0, los0)), a, b)
""")
rep("""        v_f = 1.0 - value(features(turn + 1, d, los, b2, a2), key=('f', d, los))
""", """        v_f = 1.0 - vmix(value(features(turn + 1, d, los, b2, a2), key=('f', d, los)), b2, a2)
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
