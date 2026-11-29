"""mk_r5h.py <base = V10/ab/ait_r5g2.py> <out> [NAME=value ...]: round 5 final night, healer role (2026-11-27).

Template (data/ait/r5n2/get_11_n2.json): the WIS 339 healer (life 1921, MP 6, TP 18; therapy 1-5 (area), loam 1-7,
serum 0-6 (area), antidote 0-4, elevation, knowledge, armor, solidification, dome, inversion, teleportation, grapple,
tactician bulb; explorer_rifle (heal) 7-9, b_laser (damage + heal line) 2-8, sword 1, j_laser 5-11).
Evidence (warm-up 3, r5c, 50 fights data/ait/r5n3/f, reader scratchpad r5h/heal_why.py; 'top20' = the healers of the
top-20 teams in the same fights, 11 fights):
 - the TP split is not the gap: per healer turn TP spent 15.4 (top 15.0), heals 5.2 (5.5), wisdom 1.1 (1.1),
   shields 2.6 (2.9), damage 5.4 (3.9); casts on (nearly) full allies 0.33 a turn (0.35).
 - position is: at the end of turns 2-15 (allies alive) the nearest ally is within 5 cells (therapy range) on 55% of
   turns (top 83%), nearer than the nearest enemy on 64% (85%); median nearest ally 5 (3), nearest enemy 8 (10),
   >= 10 from every enemy 41% (55%). Turns 4-8 (allies alive): nearest ally 5.6 at the start of the turn -> 5.9 at
   the end, nearest enemy 8.0 (top 3.9 -> 3.5, enemy 10.3): the end cell is chosen on our own reply / damage value
   only (no ally term; the anti-stall term pulls toward the focus), so the healer drifts off its team; mean distance
   to all allies 9.3 (top 6.2), within 5 of the front ally (nearest an enemy) 31% (52%). Heals on allies 126 a turn on turns 4-8 (top 187); its own life 73% of max on
   turns 9-15 (93%); died 23 of 50 fights (top 1 of 11), on turns 7-18 in 16 of the 23.
 - crash: 'cxy' AttributeError ('NoneType' object has no attribute 'x', ~1 a 16-30 fights, r5c too; reproduced
   locally, seed 82382328): a dead entity's cell has no valid id, and the pre-search support step can kill (b_laser
   line: damage then heal on everything in the line). (a) it killed the team focus (an enemy lightning bulb, BULB_FOCUS)
   -> turn() went on with the dead focus -> 'V10 error', fallback, the turn is lost; (b) it killed an ally (our SCI leek
   at 95 life, the damage estimate ignores crits / vulnerability; or our bulb) -> the ally list built before the casts
   still held it -> 'V10 support error', the rest of the support step lost. See FIX_DEAD.
Switches (HR = False and FIX_DEAD = False reproduce r5g2 exactly; every HR term is gated on hr_kit(): team fight,
wisdom >= every other damage / heal stat, 2+ chips that heal or raise the life of an ally - only the healer here):
HR          healer role on/off
HR_R        heal range (0 = maxr of the ally heal chip with the largest instant heal, move chips left out: therapy 5)
HR_AW       per cell beyond HR_R from each ward ally at the end cell (wards: the allied leek nearest an enemy leek,
            plus the most hurt allied leek when it misses >= HR_HURT of its max life), at most HR_CAP cells a ward
HR_ALLW     every other allied leek is a ward too, at this weight (0 = off)
HR_SCR      others' threat x HR_SCR for each other enemy leek that has one of our leeks RS_SCR_D+ cells nearer it
HR_ENDS     extra end cells per ward: the HR_ENDS least-threatened reachable cells within HR_R of it
HR_AGGR     x the damage-now term (k_aggr) for the healer
HR_STALL    x the anti-stall term (per cell beyond our attack range from the focus) for the healer
HR_SUP_FIRST leftover TP: ally support before the leftover self buffs / attacks (as RS_SUP_FIRST)
HR_JUMP     False: no teleport-then-attack plan for the healer unless it kills (warm-up 3: 58 teleports in 50
            fights, 54 followed by j_laser (no direct damage) or one sword hit: 15 TP for ~55 damage, then it stood
            next to the enemy; top-20 healers 0.5 teleports a fight)
FIX_DEAD    ally_support: re-read allies / enemies after every cast (a b_laser line can kill); turn(): re-read our /
            their entities after the pre-search support, and pick the focus again when that step killed it;
            b_laser line through an ally only when BL_KILL_M x its damage stays below the ally's life
HR_LOG      'V10Y' line per turn (wards, R, best end cell in heal range of every ward vs best outside)
Server rigs (srv_test16 4 v 4 on the warm-up template, candidate vs r5g2 = the live file, sides split; W-L-D of the
candidate; readers scratchpad r5h/hs2.py, heal_why.py, deaths.py):
  r5h1 / r5h2 (R read as 14 - inversion counted as a heal chip - so the ward term never fired): 7-8-1, 9-7
  r5h3 HR_ALLW 0 (front + hurt wards only): 7-9 | r5h6 HR_ALLW 1.0: 5-11 | r5h9 + HR_AGGR 0.5: 7-9 (local 8-8)
  r5h5 + HR_AW 0.05: 27-20-1 (48) | r5h7 + HR_STALL 0.5: 9-7 | r5h8 + HR_SCR 0.3: 9-6-1
  r5h10 + HR_STALL 0.5 + HR_SCR 0.3: 24-20-4 (48; local 4-9-3)
  all HR_ALLW 0.5 variants pooled (r5h4/5/7/8/9/10, 196 fights at that point): 112-80-4
  r5h4 = the defaults: 104-66-6 over 176 server fights (60.8% +- 3.6), local 26-20-2 (48). Server per fight, r5h4 vs
  r5g2 (+- SE): healer heals on allies 3,207 +- 148 vs 2,489 +- 158, vitality on allies 893 vs 654, taken 2,612 +- 198
  vs 3,614 +- 180, died 0.39 vs 0.59 (+- 0.04); science died 0.40 vs 0.62, fighter 0.47 vs 0.65, poisoner 0.56 vs
  0.70; team dealt to leeks 10,618 +- 382 vs 9,498 +- 448; healer end of turns 2-15: nearest ally <= 5 cells 88% vs
  59% (top-20 healers 83%), ally nearer than the nearest enemy 72% vs 55%; teleportation 1.6 -> <0.3 a fight, therapy
  2.7 -> 3.6, loam 7.3 -> 9.5; 0 V10 errors / 0 cuts (r5g2 side: the cxy error in 1 of 384 server rig fights, 3 of 48 local);
  turn ops median 1.66M vs 1.77M, max 6.02M vs 6.03M.
"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(HR='True', HR_R='0', HR_AW='0.03', HR_HURT='0.25', HR_CAP='10', HR_SCR='0.5', HR_ENDS='4', HR_STALL='1.0', HR_AGGR='1.0',
          HR_SUP_FIRST='True', HR_JUMP='False', HR_ALLW='0.5', HR_LOG='False', FIX_DEAD='True', BL_KILL_M='2.0')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v
# HR_AGGR = 1.0 emits nothing (the file stays byte-identical to the rigged r5h4)
sw['HR_AGGR_DEF'] = ('HR_AGGR = %s             # x the value of damage dealt now (and of our own HP lost on our turn) for the healer\n' % sw['HR_AGGR']
                     if float(sw['HR_AGGR']) != 1.0 else '')


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# --- globals + role helpers (before STALL_W, after rs_scr)
rep('''def rs_scr(cx, k, cell):
    x = getattr(cx, 'rsx', None)
    if x is None or RS_SCR >= 1.0 or not x[4]:
        return 1.0
    oc = cx.others[k][0]['cell']
    d = dist(oc, cell)
    for c in x[4]:
        if dist(oc, c) + RS_SCR_D <= d:
            return RS_SCR
    return 1.0
''', '''def rs_scr(cx, k, cell):
    x = getattr(cx, 'rsx', None); f_ = RS_SCR
    if x is None:
        x = getattr(cx, 'hrx', None); f_ = HR_SCR
    if x is None or f_ >= 1.0 or not x[4]:
        return 1.0
    oc = cx.others[k][0]['cell']
    d = dist(oc, cell)
    for c in x[4]:
        if dist(oc, c) + RS_SCR_D <= d:
            return f_
    return 1.0


HR = %(HR)s                 # healer role (mk_r5h): team fight, wisdom top stat, 2+ chips healing an ally
HR_R = %(HR_R)s                 # heal range (0 = read from the kit)
HR_AW = %(HR_AW)s              # per cell beyond HR_R from each ward ally at the end cell
HR_HURT = %(HR_HURT)s            # the most hurt ally is a ward too when it misses this share of its max life
HR_CAP = %(HR_CAP)s               # at most this many cells counted per ward
HR_ALLW = %(HR_ALLW)s              # every other allied leek is a ward too, at this weight
HR_LOG = %(HR_LOG)s            # 'V10Y' line per turn: best end cell in heal range of the wards vs the best overall
HR_SCR = %(HR_SCR)s              # others' threat factor behind one of our leeks (RS_SCR_D cells nearer that enemy)
HR_ENDS = %(HR_ENDS)s               # extra end cells near each ward
HR_STALL = %(HR_STALL)s            # x the anti-stall term for the healer
%(HR_AGGR_DEF)sHR_SUP_FIRST = %(HR_SUP_FIRST)s       # leftover TP: ally support before our leftover buffs / attacks
HR_JUMP = %(HR_JUMP)s           # teleport-then-attack plans for the healer (False: only when they kill)
FIX_DEAD = %(FIX_DEAD)s           # re-read entities after support casts (a kill left a dead entity in the lists)
BL_KILL_M = %(BL_KILL_M)s          # FIX_DEAD: b_laser line through an ally only when this x its damage < its life
_HRC = {}


def hr_kit():
    """Heal range of the healer role for the playing leek, or None."""
    if not HR:
        return None
    m = me()
    k = m.id
    if k not in _HRC:
        r = None
        try:
            wi = m.wisdom or 0
            if wi > 0 and wi >= max(m.strength or 0, m.magic or 0, m.science or 0, m.agility or 0):
                hs = []
                for it in items_of(m):
                    if it.weapon or it.special:
                        continue        # inversion (swap + heal, range 14) is not a heal range
                    fx = [e for e in it.effects if e[0] in (E_HEAL, E_VITALITY) and ((e[4] if e[4] is not None else 31) & T_ALLY)]
                    if fx:
                        inst = sum(avg(e) for e in fx if e[0] == E_HEAL and not (e[3] or 0))
                        hs.append((inst, it.maxr, it))
                if len(hs) >= 2:
                    r = HR_R
                    if not r:
                        b_ = max(hs, key=lambda z: (z[0], -z[1]))
                        r = b_[1] if b_[0] > 0 else min(z[1] for z in hs)
                    r = max(1, r)
        except Exception:
            r = None
        _HRC[k] = r
    return _HRC[k]


def hr_ctx():
    """(heal range, [(ward cell, weight)], front ally cell, enemy leek cells, ally leek cells) or None."""
    R = hr_kit()
    if R is None or not team_mode():
        return None
    foes = [c for c, s_ in ENEMY_ENTS if not s_]
    m = me()
    al = [a for a in Fight.getAliveAllies() if a.id != m.id and not a.summoned and a.cell is not None and (a.life or 0) > 0]
    if not foes or not al:
        return None
    front = min(al, key=lambda a: (min(dist(a.cell.id, f) for f in foes), a.id))
    wards = [(front.cell.id, 1.0)]
    hurt = max(al, key=lambda a: (((a.maxLife or 1) - (a.life or 0)) / float(a.maxLife or 1), -a.id))
    if HR_HURT and hurt.id != front.id and (hurt.maxLife or 1) - (hurt.life or 0) >= HR_HURT * (hurt.maxLife or 1):
        wards.append((hurt.cell.id, 1.0))
    if HR_ALLW:
        wards += [(a.cell.id, HR_ALLW) for a in al if all(a.cell.id != w_[0] for w_ in wards)]
    return (R, wards, front.cell.id, foes, [a.cell.id for a in al])
''' % sw)

# --- context per search
rep("    cx.rsx = rs_ctx(); cx.rs_in = None; cx.rs_out = None\n",
    "    cx.rsx = rs_ctx(); cx.rs_in = None; cx.rs_out = None\n"
    "    cx.hrx = hr_ctx() if cx.rsx is None else None\n")

# --- end-cell terms
rep("    rsx = cx.rsx\n    d_now = dist(cell0, ecell)\n",
    "    rsx = cx.rsx\n    hrx = getattr(cx, 'hrx', None)\n"
    "    if hrx is not None:\n        stall *= HR_STALL%s\n" % ('; k_aggr *= HR_AGGR' if float(sw['HR_AGGR']) != 1.0 else '') +
    "    d_now = dist(cell0, ecell)\n")
rep("        # edge discipline: dealing nothing this turn, never end inside their next-turn reach\n",
    "        if hrx is not None:\n"
    "            pen = 0.0\n"
    "            for w_, k_ in hrx[1]:\n"
    "                da = dist(e, w_)\n"
    "                if da > hrx[0]:\n"
    "                    pen += HR_AW * k_ * min(HR_CAP, da - hrx[0])\n"
    "            v -= pen\n"
    "            if HR_LOG:\n"
    "                slot = 'hr_in' if pen <= 0 else 'hr_out'\n"
    "                cur_ = getattr(cx, slot, None)\n"
    "                if cur_ is None or v > cur_[0]:\n"
    "                    setattr(cx, slot, (v, e, dealt, cx.last_reply, pen, min(dist(e, f) for f in hrx[3])))\n"
    "        # edge discipline: dealing nothing this turn, never end inside their next-turn reach\n")

# --- no teleport-then-attack for the healer unless it kills
rep("        if HUNT_N and FFA_N[0] > HUNT_N and groups[gi] in ('jump', 'inv') and B1['life'] > 0:\n",
    "        if not HR_JUMP and hrx is not None and groups[gi] == 'jump' and B1['life'] > 0:\n"
    "            continue               # healer role: teleportation is kept for fleeing / a kill\n"
    "        if HUNT_N and FFA_N[0] > HUNT_N and groups[gi] in ('jump', 'inv') and B1['life'] > 0:\n")

# --- diagnostics
rep("        tr = execute(plan, enemy)\n",
    "        if HR_LOG and cxl is not None and getattr(cxl, 'hrx', None) is not None:\n"
    "            f_ = lambda z: 'none' if z is None else 'v %.3f c %d dealt %.0f reply %.0f pen %.3f ne %d' % z\n"
    "            log('V10Y T%d wards %s R %d | in: %s | out: %s' % (Fight.turn, cxl.hrx[1], cxl.hrx[0], f_(getattr(cxl, 'hr_in', None)), f_(getattr(cxl, 'hr_out', None))))\n"
    "        tr = execute(plan, enemy)\n")

# --- extra end cells
rep("        cx.ends = []                 # deduplicated",
    "        h_ = getattr(cx, 'hrx', None)\n"
    "        if h_ is not None and HR_ENDS:\n"
    "            for w_, k_ in h_[1][:2]:\n"
    "                nr = [c for c in reach if dist(c, w_) <= h_[0]]\n"
    "                nr = sorted(nr, key=lambda c: (others_threat(cx, cx.A0, c), -min(dist(c, f) for f in h_[3]), c))[:HR_ENDS]\n"
    "                ends += [c for c in nr if c not in ends]\n"
    "        cx.ends = []                 # deduplicated")

# --- support before the leftover spender
rep("        if RS_SUP_FIRST and SUPPORT and not boss and rs_kit() is not None:\n",
    "        if SUPPORT and not boss and ((RS_SUP_FIRST and rs_kit() is not None) or (HR_SUP_FIRST and hr_kit() is not None)):\n")

# --- FIX_DEAD: stale entity lists after a support cast that killed
rep("""            if sup_pre:
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
""", """            if sup_pre:
                _GEO.clear(); _GEO_E.clear()
                if FIX_DEAD:
                    mine = [x for x in Fight.getAliveAllies() if x.cell is not None and (x.life or 0) > 0]
                    theirs = [x for x in Fight.getAliveEnemies() if x.cell is not None and (x.life or 0) > 0]
                    ENEMY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in theirs]
                    if not alive(enemy):
                        # the support step killed the focus (a b_laser line through an enemy bulb): pick again
                        log('V10G T%d focus killed by the support step, new focus' % Fight.turn)
                        enemy = focus_enemy()
                        if enemy is None or not alive(enemy):
                            return
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
""")
rep("""    for _ in range(5):
        if over(0.3):
            break
        reach = reachable(m.cell.id, m.mp or 0) if (pre and not moved and (m.mp or 0) > 0) else None
""", """    for _ in range(5):
        if over(0.3):
            break
        if FIX_DEAD:
            foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
            allies = [a for a in Fight.getAliveAllies() if a.cell is not None and (a.life or 0) > 0]
        reach = reachable(m.cell.id, m.mp or 0) if (pre and not moved and (m.mp or 0) > 0) else None
""")
rep("""            if ally:
                if d >= life:
                    bad = True; break
""", """            if ally:
                if d * (BL_KILL_M if FIX_DEAD else 1.0) >= life:
                    bad = True; break
""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
