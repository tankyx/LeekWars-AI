"""mk_r5e.py <base = V10/ab/ait_r5c.py> <out> [NAME=value ...]: round 5 fixes for the warm-up 2 template (2026-11-27).

Template of warm-up 2 (data/ait/r5n2/get_11_n2.json): 0 poisoner MAG 272 (life 1493), 1 STR 444 / RES 262 fighter
(1497), 2 SCI 490 science (1421), 3 main healer WIS 339 (1921). Evidence: the 13 warm-up 2 fights in data/ait/r5n2/f
(our V10 logs), 3 losses (Matux x2, rrock): our fighter dies first (T5-T7), then the healer.

COH          team fights: an end cell more than COH_D cells from the nearest allied leek (positions at plan time,
             summons left out) costs COH_W a cell in the plan score. Warm-up 2: our nearest-ally distance on T2-12 was
             8.1 in the two Matux losses (50% of leek-turns within 6) vs 2.8 for Matux (100%), 6.2 vs 4.0 vs rrock. Our
             fighter walked in alone (5 cells from the enemy while the others stood 10-21 away), took 1,270 + 1,101
             and died T5; the science leek stood 17-21 cells away with no attack plan for 7 turns; carapace (range
             1-6, never on ourselves), therapy (1-5), armor (0-4) need an ally in range after the plan, so the fighter
             ended 21 of 128 turns with 17-18 TP unspent and cast carapace 1.8 a fight (top teams 12).
TEAM_HUNT    team fights (2+ enemy leeks): teleport-then-hit ('jump') and inversion ('inv') plans only when they kill,
             as HUNT_N does in free-for-all (FFA_N is 1 in team fights). The healer teleported 9 times and inverted 6
             in 13 fights for <= 138 damage; in the loss 54992182 it teleported into 1,252 predicted threat to j_laser a
             bulb and died T7. Server rigs: 3 of the 4 configs with it lost to r5c (10-20 in all), so it stays OFF.
SUP_REACH    support danger = enemy leeks whose MP + longest damage / poison range + SUP_REACH_PAD cover the ally,
             instead of MP + 7 (enemies here shoot from 10-12). Rigs: no gain, stays OFF.
POIS_K       (switch of mk_r5, 1.0 in r5c) weight of queued poison in the plan (our poison 604 a fight vs 3,139 for
             Matux). 1.5 in the first rig: the poisoner dove and died every fight (1.00 vs 0.50), stays 1.0.
Server rigs on the new template (srv_test16 4 v 4 mirror vs r5c, sides split; W-L-D of the candidate, 104 fights):
  TEAM_HUNT+SUP_REACH+POIS_K 1.5: 1-5 | TEAM_HUNT+SUP_REACH: 2-6 | +COH 5/0.015: 5-3 | COH 5/0.015+TEAM_HUNT: 2-6
  COH 5/0.015: 5-9-2 | COH 4/0.03: 12-12 | COH 4/0.03 + COH_MIN 3: 6-10. No config beats r5c.
  COH 4/0.03 (24 fights): nearest ally 3.6 vs 6.2, carapace 5.3 / 5.4 a fight (fighter / science) vs 1.8 / 2.6, healer
  heals 3,783 vs 2,734, fighter alive 16 vs 13 turns, deaths flat; but fighter / science damage -6% / -5%, team poison
  dealt -20%, damage from multi-hit area casts on us x2 (1,541 vs 738 a fight), science leek takes +55%.
Switches off (COH=False TEAM_HUNT=False SUP_REACH=False POIS_K=1.0) compute what r5c computes (code diff: the off
paths return the same values; local equiv runs are not deterministic under load, r5c run twice gave 1,751 / 1,209 actions).
Defaults = the best rig config (COH 4 / 0.03, the rest off): a parity trade, NOT recommended over r5c for warm-up 3."""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(TEAM_HUNT='False', SUP_REACH='False', SUP_REACH_PAD='1', POIS_K='1.0', COH='True', COH_D='4', COH_W='0.03', COH_MIN='0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# --- POIS_K
rep("POIS_K = 1.0           #", "POIS_K = %(POIS_K)s           #" % sw)

# --- TEAM_HUNT: the HUNT_N gate also in team fights
rep("HUNT_N = 3             #", "TEAM_HUNT = %(TEAM_HUNT)s       # team fights (2+ enemy leeks): teleport / inversion plans only when they kill\n"
    "HUNT_N = 3             #" % sw)
rep("    best = (-1.0, None, None); evaluated = 0\n",
    "    best = (-1.0, None, None); evaluated = 0\n"
    "    t_hunt = False\n"
    "    if TEAM_HUNT and HUNT_N:\n"
    "        try:\n"
    "            t_hunt = team_mode() and sum(1 for x in Fight.getAliveEnemies() if not x.summoned and (x.life or 0) > 0) >= 2\n"
    "        except Exception:\n"
    "            t_hunt = False\n")
rep("        if HUNT_N and FFA_N[0] > HUNT_N and groups[gi] in ('jump', 'inv') and B1['life'] > 0:\n",
    "        if HUNT_N and (FFA_N[0] > HUNT_N or t_hunt) and groups[gi] in ('jump', 'inv') and B1['life'] > 0:\n")

# --- SUP_REACH: danger on an ally from the enemies' real reach
rep("def sup_danger(a, foes):\n    if a.cell is None:\n        return 0.0\n    n = 0\n    for e in foes:\n"
    "        if dist(e.cell.id, a.cell.id) <= (e.mp or 0) + 7:\n",
    '''SUP_REACH = %(SUP_REACH)s       # support danger: enemy leeks whose MP + longest damage / poison range (+ pad) cover the ally
SUP_REACH_PAD = %(SUP_REACH_PAD)s
_SUPR = {}


def sup_reach(e):
    if not SUP_REACH:
        return (e.mp or 0) + 7
    k = (Fight.turn, me().id, e.id, e.mp)      # one AI may run several leeks: never reuse another leek's value
    r = _SUPR.get(k)
    if r is None:
        r = (e.mp or 0) + 7
        try:
            x = my_reach(e)
            if x > (e.mp or 0):
                r = x + SUP_REACH_PAD
        except Exception:
            pass
        _SUPR[k] = r
    return r


def sup_danger(a, foes):
    if a.cell is None:
        return 0.0
    n = 0
    for e in foes:
        if dist(e.cell.id, a.cell.id) <= sup_reach(e):
''' % sw)
# --- COH: team cohesion (end cells far from every allied leek cost a little)
rep("STALL_W = 0.01     #", "COH = %(COH)s           # team fights: ending more than COH_D cells from the nearest allied leek costs COH_W a cell\n"
    "COH_D = %(COH_D)s\nCOH_W = %(COH_W)s\n"
    "COH_MIN = %(COH_MIN)s          # ... and nearer than COH_MIN cells to it costs COH_W a cell too (area attacks catch a clump)\n"
    "STALL_W = 0.01     #" % sw)
rep("    stall = STALL_W * pr * AGGRO; ramp = min(1.0, t / 8.0)\n",
    "    stall = STALL_W * pr * AGGRO; ramp = min(1.0, t / 8.0)\n"
    "    coh_cells = [c for c, s_ in ALLY_ENTS if not s_] if COH else []\n")
rep("            v -= stall * (de - maxr) * ramp\n",
    "            v -= stall * (de - maxr) * ramp\n"
    "        if coh_cells:\n"
    "            nd = min(dist(e, c) for c in coh_cells)\n"
    "            if nd > COH_D:\n"
    "                v -= COH_W * (nd - COH_D)\n"
    "            elif nd < COH_MIN:\n"
    "                v -= COH_W * (COH_MIN - nd)\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
