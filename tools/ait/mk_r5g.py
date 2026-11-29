"""mk_r5g.py <base = V10/ab/ait_r5c.py> <out> [NAME=value ...]: round 5 final night, ranged science leek role (2026-11-27).

Template (data/ait/r5n2/get_11_n2.json): the SCI 490 leek (life 1421, the lowest of our four; MP 5; quantum_rifle 5-10,
j_laser 5-11, alteration 6-12, desintegration 1-6, carapace ally-only 1-6, rage / reflexes / doping area buffs).
Evidence (13 warm-up 2 fights in data/ait/r5n2/f, server rigs data/ait/srv_r5g*/, readers in the session scratchpad
r5g/: sci_why.py per-turn rows, casts.py, hs.py hard stats per build, q.py V10Q in/out values):
 - warm-up 2: 35 of its 128 turns started >= 17 cells from every enemy leek; it dealt damage on 33 of 128 turns; on
   turns 2-8 it ended on a cell with 0 predicted threat from the non-focus enemies on 42% of turns (fighter 11%,
   healer 34%, poisoner 24%): with 1,421 life the reply model (focus' exact reply + OTHERS_W x the 2 most threatening
   other leeks' full kits, each assumed to shoot THIS leek) makes every cell inside the enemies' reach expensive, the
   only anti-stall term (STALL_W 0.01 a cell, vs the focus only, ramped) is far too small, so it backs off to 18-21
   whenever they come within 15-17 (54992182: nearest enemy 26 -> 23 -> 17 -> 23 -> 15 -> 18, end 19-21).
 - V10A "attacking plans evaluated=0" does not mean no attack existed: n_atk counts plans with DIRECT damage only; a
   nova plan (desintegration, alteration, quantum into a shield) books dealt 0.
 - local debug (V10P, 4 fights, 73 turns): the team focus had no attack cell on 42 turns, another enemy leek had one
   on 19 of them; RS_FOCUS (retarget to it) was tried: rig 7-8-1, SCI taken x1.7 -> stays OFF.
 - support: carapace (ally-only, 1-6) needs an ally in range; leftover TP went to reflexes / sword air swings before
   ally_support ran: carapace 1.6 a fight (top-20 SCI leeks 9.1). doping (ally-only STR buff + aftereffect): 0 casts
   (top 3.5) - not touched.
Server rigs (srv_test16 4 v 4 vs r5c, sides split, W-L-D of the candidate):
  r5g1 RS_W 0.03 + RS_AW 0.02 + ends + sup-first: 12-19-1 (32) | r5g3 = r5g1 + RS_FOCUS: 7-8-1 (16, SCI taken +71%)
  r5g5 RS_SCR 0.5 only: 8-7-1 (16) | r5g6 = r5g2 with RS_W 0.05: 8-8 (16) | r5g2 = the defaults (RS_W 0.03, RS_AW 0.02, RS_SCR 0.5, RS_ENDS 4, RS_SUP_FIRST): 50-44-2 over 96 server fights,
  16-15-1 over 32 local. Server per fight, r5g2 vs r5c: SCI dealt to leeks 1,640 vs 1,577 (first 12 turns 903 vs 813),
  taken 2,061 vs 1,954 (12 turns 904 vs 816), died 0.50 vs 0.53, carapace 3.7 vs 2.2, end cell nearest enemy 7.1 vs
  8.6 (<= 10: 81% vs 70%), nearest ally 4.7 vs 6.4; fighter dealt 3,098 vs 2,522, died 0.54 vs 0.64; healer died 0.46
  vs 0.53; team direct 5,440 vs 4,696, poison 3,089 vs 3,501; 0 cuts, 1 V10 error (the healer's pre-existing
  cxy(None) bug, also seen on r5c). Local: SCI dealt 1,911 vs 1,580, taken 2,360 vs 2,068. A small, noisy gain.
  Tested file: V10/ab/ait_r5g2.py (built before RS_FOCUS was added; the defaults now add only that dead, off code).
Switches (RS = False reproduces r5c; every term is gated on rs_on(): team fight, science >= every other damage /
heal stat, an offensive weapon reaching >= 8 cells - only the SCI leek of this template):
RS_W         per cell beyond our longest weapon range from the NEAREST enemy leek (not only the focus) at the end cell
RS_AW / RS_AD  per cell beyond our ally-shield range (carapace max range, read from the kit) from the most exposed
             allied leek (the one nearest to an enemy leek at plan time)
RS_SCR / RS_SCR_D  others' threat on a cell x RS_SCR for each other enemy leek that has one of our leeks at least
             RS_SCR_D cells nearer to it than that cell (screened: it shoots the leek in front first)
RS_ENDS      extra end cells per turn: the RS_ENDS least-threatened reachable cells within weapon range of an enemy
             leek (farthest first) and the RS_ENDS least-threatened within ally-shield range of the exposed ally
RS_SUP_FIRST leftover TP: ally support (carapace) before the leftover self buffs / attacks
RS_LOG       'V10Q' line per turn: best end-cell value within weapon range of an enemy leek vs beyond it
             (value, cell, nearest enemy, dealt, predicted reply incl. others, penalty)
"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(RS='True', RS_W='0.03', RS_AW='0.02', RS_AD='0', RS_SCR='0.5', RS_SCR_D='2', RS_ENDS='4', RS_SUP_FIRST='True',
          RS_LOG='True', RS_FOCUS='False', RS_FOCUS_N='1')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# --- globals + role helpers (after STALL_W)
rep("STALL_W = 0.01     #", '''RS = %(RS)s                 # ranged science role (mk_r5g): team fight, science top stat, a weapon reaching >= 8
RS_W = %(RS_W)s               # per cell beyond our longest weapon range from the nearest enemy leek
RS_AW = %(RS_AW)s              # per cell beyond our ally-shield range from the most exposed allied leek
RS_AD = %(RS_AD)s                 # ally-shield range (0 = read from the kit, 6 if none)
RS_SCR = %(RS_SCR)s              # others' threat factor when one of our leeks stands RS_SCR_D+ cells nearer that enemy
RS_SCR_D = %(RS_SCR_D)s
RS_ENDS = %(RS_ENDS)s               # extra end cells (in weapon range / near the exposed ally)
RS_SUP_FIRST = %(RS_SUP_FIRST)s       # leftover TP: ally support before our leftover buffs / attacks
RS_LOG = %(RS_LOG)s
_RSC = {}


def rs_kit():
    """(weapon range, ally-shield range) of the ranged science role for the playing leek, or None."""
    if not RS:
        return None
    m = me()
    k = m.id
    if k not in _RSC:
        r = None
        try:
            sc = m.science or 0
            if sc > 0 and sc >= max(m.strength or 0, m.magic or 0, m.wisdom or 0, m.agility or 0):
                its = items_of(m)
                wr = max([it.maxr for it in its if it.weapon and it.offensive] + [0])
                if wr >= 8:
                    ad = RS_AD
                    if not ad:
                        ad = max([it.maxr for it in its if not it.weapon and it.types & {E_ABS_SHIELD, E_REL_SHIELD}
                                  and it.minr >= 1] + [0]) or 6
                    r = (wr, ad)
        except Exception:
            r = None
        _RSC[k] = r
    return _RSC[k]


def rs_ctx():
    """(weapon range, enemy leek cells, exposed ally cell or None, ally-shield range, ally leek cells) or None."""
    kit = rs_kit()
    if kit is None or not team_mode():
        return None
    foes = [c for c, s_ in ENEMY_ENTS if not s_]
    al = [c for c, s_ in ALLY_ENTS if not s_]
    if not foes:
        return None
    front = None
    if al:
        front = min(al, key=lambda c: (min(dist(c, f) for f in foes), c))
    return (kit[0], foes, front, kit[1], al)


def rs_scr(cx, k, cell):
    x = getattr(cx, 'rsx', None)
    if x is None or RS_SCR >= 1.0 or not x[4]:
        return 1.0
    oc = cx.others[k][0]['cell']
    d = dist(oc, cell)
    for c in x[4]:
        if dist(oc, c) + RS_SCR_D <= d:
            return RS_SCR
    return 1.0


STALL_W = 0.01     #''' % sw)

# --- context per search
rep("    global LAST_CX\n    LAST_CX = cx\n",
    "    global LAST_CX\n    LAST_CX = cx\n"
    "    cx.rsx = rs_ctx(); cx.rs_in = None; cx.rs_out = None\n")

# --- end-cell terms
rep("    stall = STALL_W * pr * AGGRO; ramp = min(1.0, t / 8.0)\n",
    "    stall = STALL_W * pr * AGGRO; ramp = min(1.0, t / 8.0)\n"
    "    rsx = cx.rsx\n")
rep("            v -= stall * (de - maxr) * ramp\n",
    "            v -= stall * (de - maxr) * ramp\n"
    "        if rsx is not None:\n"
    "            ne = min(dist(e, c_) for c_ in rsx[1]); pen = 0.0\n"
    "            if ne > rsx[0]:\n"
    "                pen += RS_W * (ne - rsx[0])\n"
    "            if rsx[2] is not None:\n"
    "                da = dist(e, rsx[2])\n"
    "                if da > rsx[3]:\n"
    "                    pen += RS_AW * (da - rsx[3])\n"
    "            v -= pen\n"
    "            if RS_LOG:\n"
    "                slot = 'rs_in' if ne <= rsx[0] else 'rs_out'\n"
    "                cur_ = getattr(cx, slot)\n"
    "                if cur_ is None or v > cur_[0]:\n"
    "                    setattr(cx, slot, (v, e, ne, dealt, cx.last_reply, pen))\n")

# --- screened others' threat
rep("        tot += v\n    return OTHERS_W * tot\n",
    "        tot += v * rs_scr(cx, k, cell)\n    return OTHERS_W * tot\n")
rep("            tot += max(0.0, a['life'] - a2['life']); n += 1; cx.n_exact += 1\n        else:\n            tot -= ng\n",
    "            tot += max(0.0, a['life'] - a2['life']) * rs_scr(cx, k, cell); n += 1; cx.n_exact += 1\n"
    "        else:\n            tot -= ng * rs_scr(cx, k, cell)\n")

# --- extra end cells
rep("        cx.ends = []                 # deduplicated",
    "        x_ = getattr(cx, 'rsx', None)\n"
    "        if x_ is not None and RS_ENDS:\n"
    "            nf = {c: min(dist(c, f) for f in x_[1]) for c in reach}\n"
    "            inr = sorted([c for c in reach if nf[c] <= x_[0]], key=lambda c: (others_threat(cx, cx.A0, c), -nf[c], c))[:RS_ENDS]\n"
    "            near = sorted([c for c in reach if x_[2] is not None and dist(c, x_[2]) <= x_[3]],\n"
    "                          key=lambda c: (others_threat(cx, cx.A0, c), nf[c], c))[:RS_ENDS] if x_[2] is not None else []\n"
    "            ends += [c for c in inr + near if c not in ends]\n"
    "        cx.ends = []                 # deduplicated")

# --- support before the leftover spender
rep("        tr += ' | left: ' + (spend_leftover(",
    "        if RS_SUP_FIRST and SUPPORT and not boss and rs_kit() is not None:\n"
    "            try:\n"
    "                tr += ally_support(False)\n"
    "            except Exception as ex:\n"
    "                log('V10 support error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "        tr += ' | left: ' + (spend_leftover(")

# --- own target when the team focus is out of our reach
rep("    else:\n        enemy = focus_enemy()\n    if enemy is None:\n        return\n",
    "    else:\n        enemy = focus_enemy()\n"
    "        if RS_FOCUS and enemy is not None:\n"
    "            try:\n"
    "                enemy = rs_focus(enemy)\n"
    "            except Exception as ex:\n"
    "                log('V10 rs error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "    if enemy is None:\n        return\n")
rep("def alive(e):\n", '''RS_FOCUS = %(RS_FOCUS)s           # ranged science role: the team focus has no attack cell this turn -> an enemy leek that has one
RS_FOCUS_N = %(RS_FOCUS_N)s            # attack cells needed on the focus to keep it


def rs_focus(enemy):
    """The team focus unless no reachable cell has a usable attack on it while another enemy leek has some: then
    the attackable enemy leek with the lowest effective life (life + absolute shield, ties by most attack cells)."""
    if rs_kit() is None or not team_mode() or enemy is None or enemy.cell is None:
        return enemy
    _GEO.clear(); _GEO_E.clear()          # one AI plays four leeks: no line of sight from another leek's turn
    m = me()
    offs = [it for it in items_of(m) if it.offensive and not it.special and not it.is_si and it.cooldown_now() == 0
            and it.cost <= (m.tp or 0)]
    if not offs:
        return enemy
    mr = max(it.maxr for it in offs)
    reach = reachable(m.cell.id, m.mp or 0)

    def n_cells(e, cap):
        n = 0; oc = e.cell.id
        for c in reach:
            if dist(c, oc) <= mr and usable_from(c, oc, offs):
                n += 1
                if n >= cap:
                    break
        return n
    if n_cells(enemy, RS_FOCUS_N) >= RS_FOCUS_N:
        return enemy
    best = None
    for e in Fight.getAliveEnemies():
        if e.summoned or e.cell is None or (e.life or 0) <= 0 or e.id == enemy.id or invincible(e):
            continue
        if dist(m.cell.id, e.cell.id) > (m.mp or 0) + mr:
            continue
        k = n_cells(e, 6)
        if k <= 0:
            continue
        sc = ((e.life or 0) + (e.absoluteShield or 0), -k, e.id)
        if best is None or sc < best[0]:
            best = (sc, e)
    if best is None:
        return enemy
    log('V10Q T%%d focus %%s -> %%s (no attack cell on the focus)' %% (Fight.turn, enemy.name, best[1].name))
    return best[1]


def alive(e):
''' % sw)

# --- diagnostics
rep("        tr = execute(plan, enemy)\n",
    "        if RS_LOG and cxl is not None and getattr(cxl, 'rsx', None) is not None:\n"
    "            f_ = lambda z: 'none' if z is None else 'v %.3f c %d ne %d dealt %.0f reply %.0f pen %.3f' % z\n"
    "            log('V10Q T%d in: %s | out: %s' % (Fight.turn, f_(cxl.rs_in), f_(cxl.rs_out)))\n"
    "        tr = execute(plan, enemy)\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
