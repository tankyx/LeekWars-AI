"""mk_hunt.py <base file (ait_r3x lineage)> <out file> [NAME=value ...]: kills, teleportation and inversion in a
free-for-all (AI tournament mode 3).

Why (20 official tests of ait_r3x, 2026-11-25): in a battle royale a kill gives +10 power and half of the victim's
power for the rest of the fight. We entered 11 final duels: 6 won of the 8 with more power than the other leek, 0 of
the 3 with less. Other leeks took 111 kills while we were alive; half of the victims under 800 life stood beyond
walking reach but within teleport reach, and with 2-4 enemies left we often had no attack at all. The winners take
those kills with teleportation (nearest enemy 12 cells away before, 530 damage after, a kill on 27% of the casts) and
inversion (target at 5 cells, 840 damage on it after the swap, a kill on 33%).

KILL_POW   a plan that kills the focus is worth KILL_POW x (10 + victim's power / 2) / (100 + our power) - the share
           of our damage multiplier the kill adds - instead of the flat FFA_KILL (0 = flat).
TELE       teleport-then-shoot plans (the JUMP_REACH plans of V10/src, off on the ladder): walk, teleport onto a cell
           no walk reaches, attack, then walk on with the MP left to the cell the other leeks threaten least.
TELE_KILL  teleportation ready and an enemy leek beyond walking reach that one teleport + one item kills: it becomes
           the focus of the turn (the one holding the most power), unless the focus in reach is itself a kill.
TELE_FLEE  in danger (what the enemies can deal on our cell >= FLEE_DANGER x our life): plans that cast heal / shield
           chips, then teleport to the cell farthest from every enemy leek.
INV        inversion as the opener of an attack: swap cells with the focus (range 1-14 in line), 20% vulnerability on
           it for the rest of the turn, then the best pack with the TP left. The swap is simulated: our end cell is
           the target's old cell (the other leeks' threat is read there); the target's reply is mirrored.
HUNT_N     with more than HUNT_N enemy leeks alive, a teleport-then-shoot or inversion plan is kept only if it kills
           the focus (teleportation: cooldown 10; inversion: its vulnerability serves every other leek until our
           next turn). 0 = no gate. First server fights without it: teleport + one sword hit on turn 3, inversion
           every 4 turns as a damage filler (55 casts in 3 fights, no kill).
FLEE_LIFE  flee plans only in an emergency: our life - what they can deal on our cell < FLEE_LIFE x our max life
           (first fights: flights at full life on turns 3-4, the chip then missing for 10 turns).
Switches: KILL_POW=1.0 TELE=True TELE_KILL=True TELE_FLEE=True FLEE_LIFE=0.35 INV=True HUNT_N=3"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(KILL_POW='1.0', TELE='True', TELE_KILL='True', TELE_FLEE='True', FLEE_LIFE='0.35', INV='True', HUNT_N='3')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# ---- switches + helpers (next to the free-for-all block) ------------------------------------------------------
rep("FFA = True             # free-for-all scoring while 2+ enemy leeks are alive and we have no allied leek\n",
    '''E_PERMUT = 11          # inversion: caster and target swap cells
KILL_POW = %(KILL_POW)s         # free-for-all: kill value = KILL_POW x (10 + victim's power / 2) / (100 + our power); 0 = flat FFA_KILL
TELE_KILL = %(TELE_KILL)s       # teleportation ready: an enemy leek out of walking reach that teleport + one item kills becomes the focus
TELE_FLEE = %(TELE_FLEE)s       # in danger: heal / shield chips, then teleport to the cell farthest from every enemy leek
FLEE_LIFE = %(FLEE_LIFE)s       # ... when our life - what they can deal on our cell next turn < this share of our max life
HUNT_N = %(HUNT_N)s             # more enemy leeks alive than this: teleport-then-shoot / inversion plans only when they kill (0 = no gate)
FLEE_CELLS = 3
INV_ON = %(INV)s          # inversion (swap + vulnerability on the focus) as the opener of an attack
INV_CELLS = 6          # attack cells tried for it
JUMP_END_SCAN = 30


def kill_bonus(A1, B0):
    """Free-for-all: what killing B0 gives us (+10 power and half of its power, for the rest of the fight), as a
    share of our damage multiplier."""
    if KILL_POW <= 0:
        return FFA_KILL
    return KILL_POW * (10.0 + 0.5 * max(0.0, B0.get('power', 0) or 0)) / (100.0 + max(0.0, A1.get('power', 0) or 0))


def jump_ends(cx, c1, mp, bcell):
    """End cells after a teleport or a swap (the walk cells of the turn's start no longer apply): within `mp` steps
    of c1, the 2 the other enemy leeks threaten least, the 2 farthest from the target, the 2 nearest hidden from it."""
    k = ('j', c1, mp, bcell)
    r = cx.lends.get(k)
    if r is None:
        rc = [(c, st) for c, st in reachable(c1, min(mp, 6)).items() if c != c1]
        r = []
        if rc:
            far = sorted(rc, key=lambda x: (-dist(x[0], bcell), x[1]))[:2]
            hid = [x for x in sorted(rc, key=lambda x: x[1])[:JUMP_END_SCAN] if not geo(x[0], bcell)[1]][:2]
            safe = sorted(rc, key=lambda x: (others_threat(cx, cx.A0, x[0]), -dist(x[0], bcell)))[:2] if cx.others else []
            for c, _ in safe + far + hid:
                if c not in r:
                    r.append(c)
        cx.lends[k] = r
    return r


def one_item_kill(A, Bx, tp, weapon):
    """Conservative kill check, geometry left out: ONE of our ready damage items, repeated as often as `tp` and its
    uses per turn allow, takes Bx to 0."""
    for it in A['items']:
        if not it.offensive or it.special or it.is_si or it.heals_target or not it.harms or it.current_cooldown() > 0:
            continue
        left = tp - (1 if it.weapon and weapon != it.id else 0)
        a = copy_side(A); b = copy_side(Bx); s = {'tp': 0, 'mp': 0}; n = 0
        while left >= it.cost and n < it.max_uses and (n == 0 or it.weapon or it.cooldown == 0):
            apply_item(it, a, b, s); left -= it.cost; n += 1
            if b['life'] <= 0:
                return True
    return False


def tele_kill_target(A, B, enemy, theirs, m):
    """Free-for-all, teleportation ready: an enemy leek beyond walking reach that one teleport + one item kills -
    the one holding the most power (its killer takes half of it). None: keep the focus."""
    foes = [x for x in theirs if not x.summoned and x.cell is not None and (x.life or 0) > 0 and not invincible(x)]
    if len(foes) < 2 or len([a for a in Fight.getAliveAllies() if not a.summoned]) > 1:
        return None
    tp = m.tp or 0; mp = m.mp or 0
    tele = [it for it in A['items'] if E_TELEPORT in it.types and it.current_cooldown() == 0 and it.cost < tp]
    if not tele:
        return None
    T = tele[0]; wid = m.weapon.id if m.weapon is not None else -1
    walk = mp + FFA_REACH
    if dist(A['cell'], B['cell']) <= walk and one_item_kill(A, B, tp, wid):
        return None                    # the focus in walking reach is itself a kill
    maxr = max([it.maxr for it in A['items'] if it.offensive and not it.special and it.harms] + [0])
    far = []
    for x in foes:
        d = dist(A['cell'], x.cell.id)
        if x.id != enemy.id and walk < d <= mp + T.maxr + maxr - 2:
            far.append(((x.life or 0) + (x.absoluteShield or 0), x.id, x))
    far.sort()
    best = None; bk = None
    for _, _, x in far[:3]:
        if one_item_kill(A, snapshot(x, theirs), tp - T.cost, wid):
            k = (-(x.power or 0), x.life or 0, x.id)
            if bk is None or k < bk:
                best, bk = x, k
    return best


FFA = True             # free-for-all scoring while 2+ enemy leeks are alive and we have no allied leek
''' % sw)

# ---- kill value -----------------------------------------------------------------------------------------------
rep("    if a['life'] <= 0:\n        return FFA_KILL\n    d = 99\n",
    "    kb = kill_bonus(A1, cx.B0)\n"
    "    if a['life'] <= 0:\n        return min(kb, FFA_KILL)       # a kill before we die: one place, no more\n    d = 99\n")
rep("    return FFA_KILL + FFA_W[0] + (1.0 - FFA_W[0]) * ffa_self(a, cx.B0, t, d, True)\n",
    "    return kb + FFA_W[0] + (1.0 - FFA_W[0]) * ffa_self(a, cx.B0, t, d, True)\n")
rep("            log('V10B T%d free-for-all n %d w %.2f' % (Fight.turn, FFA_N[0], FFA_W[0]))\n",
    "            log('V10B T%d free-for-all n %d w %.2f | power %d, focus %s power %d life %d, kill worth %.2f' % (\n"
    "                Fight.turn, FFA_N[0], FFA_W[0], A.get('power', 0), enemy.name, B.get('power', 0), B['life'], kill_bonus(A, B)))\n")

# ---- teleport-then-shoot plans --------------------------------------------------------------------------------
rep("JUMP_REACH = False\n", "JUMP_REACH = %(TELE)s\n" % sw)
# two plans that differ only by the landing cell are two plans
rep("        sig = tuple((s[0], s[1] if s[0] == 'move' else s[1].id) for s in plan)\n",
    "        sig = tuple((s[0], s[1] if s[0] == 'move' else ((s[1].id, s[2]) if s[1].special else s[1].id)) for s in plan)\n")

# ---- inversion in the plan simulator --------------------------------------------------------------------------
rep("            if not can_use(it, cell, tgt, sim):\n                return None\n            if it.weapon and sim['weapon'] != it.id:\n",
    "            if INV_ON and E_PERMUT in it.types:\n"
    "                # inversion: the caster and the enemy leek on the target cell swap cells; its enemy-flagged\n"
    "                # effects (20% vulnerability, 1 turn) land on it\n"
    "                if tgt != B['cell'] or B['life'] <= 0 or not can_use(it, cell, tgt, sim):\n"
    "                    return None\n"
    "                sim['tp'] -= it.cost\n"
    "                sim['uses'][it.id] = sim['uses'].get(it.id, 0) + 1\n"
    "                apply_item(it, A, B, sim)\n"
    "                B['cell'] = cell; cell = tgt; sim['swap'] = True\n"
    "                continue\n"
    "            if not can_use(it, cell, tgt, sim):\n                return None\n            if it.weapon and sim['weapon'] != it.id:\n")

# ---- plan generation: inversion openers, flee plans -----------------------------------------------------------
rep("    if PREP_BURST and not cand:\n",
    '''    if INV_ON and offensive:
        # inversion first (4 TP: swap + 20% vulnerability on the focus), then the best pack with the TP left; after
        # the swap we stand on the target's cell and it stands on ours, so the pack built for c -> target is cast back
        for iv in [it for it in items if E_PERMUT in it.types and it.offensive and it.current_cooldown() == 0 and it.cost < tp0][:1]:
            n_inv = 0
            for c in cells:
                if n_inv >= INV_CELLS or over(0.5):
                    break
                g = geo(c, ecell)
                if g[0] < iv.minr or g[0] > iv.maxr or not launch_geo(iv.launch, g[2], g[3]) or (iv.los and not g[1]):
                    continue
                if not usable_from(c, ecell, offensive):
                    continue
                n_inv += 1
                for gi, pre in enumerate(prefixes[:2]):
                    left = tp0 - pre_costs[gi] - iv.cost
                    if left <= 0:
                        continue
                    for key in ('dp', 'raw'):
                        att = packed(c, key, left)
                        if att:
                            add(pre + mv(c) + [('use', iv, ecell)] + at(att, c), 'inv')
    if TELE_FLEE and FFA_N[0] > 1:
        tele_f = [it for it in items if E_TELEPORT in it.types and it.current_cooldown() == 0 and it.cost <= tp0]
        if tele_f:
            danger = others_threat(cx, A, cell0) + (B['kit'][1] if dist(cell0, ecell) <= B.get('mp_live', 0) + cx.b_maxr else 0.0)
            if A['life'] - danger < FLEE_LIFE * max(1.0, A['max']):
                T = tele_f[0]
                foes = [ecell] + [O['cell'] for O, _ in cx.others]
                lx, ly = cxy(cell0); found = []
                for dx in range(-T.maxr, T.maxr + 1):
                    for dy in range(-(T.maxr - abs(dx)), T.maxr - abs(dx) + 1):
                        if abs(dx) + abs(dy) < max(1, T.minr):
                            continue
                        n = Field.cellFromXY(lx + dx, ly + dy)
                        if n is None or n.obstacle or not n.empty:
                            continue
                        found.append((-min(dist(n.id, f) for f in foes), n.id))
                found.sort()
                f_heal = sorted(heals, key=lambda i: -sum(avg(e) for e in i.effects if e[0] in (E_HEAL, E_VITALITY)))
                f_sh = [it for it in shields if it not in res_amp]
                n_ok = 0
                for _, L in found:
                    if n_ok >= FLEE_CELLS or over(0.45):
                        break
                    g = geo(cell0, L)
                    if not launch_geo(T.launch, g[2], g[3]) or (T.los and not g[1]):
                        continue
                    n_ok += 1
                    seen_f = []
                    for theme in ([], f_heal + f_sh, f_sh + f_heal):
                        st_ = fill_self(theme, tp0 - T.cost)
                        ids_ = [it.id for it in st_]
                        if ids_ in seen_f:
                            continue
                        seen_f.append(ids_)
                        add([('use', it, cell0) for it in st_] + [('use', T, L)], 'flee')
    if PREP_BURST and not cand:
''')

# ---- scoring: end cells after a teleport / swap, the swap in the leaf -----------------------------------------
rep("        ends = end_cells(cx, c1, reach, ecell)\n        if END_LOCAL and sim['mp'] > 0:\n",
    "        if groups[gi] in ('jump', 'flee', 'inv'):\n"
    "            # after a swap the reply is mirrored from the cell we cast from: only a kill may walk on\n"
    "            ends = [c1] + (jump_ends(cx, c1, sim['mp'], B1['cell']) if sim['mp'] > 0 and (B1['life'] <= 0 or not sim.get('swap')) else [])\n"
    "        else:\n"
    "            ends = end_cells(cx, c1, reach, ecell)\n"
    "        if END_LOCAL and sim['mp'] > 0:\n")
rep("        de = dist(e, ecell)\n        if is_setup and de > setup_reach:\n",
    "        de = dist(e, B1['cell'])\n        if is_setup and de > setup_reach:\n")
rep("            v = leaf(cx, A1, B1, e, t, sigb[0])\n            if REPLY_CUT and cx.cut:\n",
    "            if sim.get('swap'):\n"
    "                # mirror: their reply as if we stood where they now stand; the other leeks' threat on our real cell\n"
    "                v = leaf(cx, A1, B1, B1['cell'], t, sigb[0], e)\n"
    "            else:\n"
    "                v = leaf(cx, A1, B1, e, t, sigb[0])\n"
    "            if REPLY_CUT and cx.cut:\n")
rep("                      (dealt, Field.cellDistance(e, ecell), bool(Field.lineOfSight(e, ecell)), cx.last_reply))\n",
    "                      (dealt, geo(e, B1['cell'])[0], geo(e, B1['cell'])[1], cx.last_reply))\n")
rep("def leaf(cx, A1, B1, our_cell, turn, sig):\n", "def leaf(cx, A1, B1, our_cell, turn, sig, real=None):\n")
rep("    k = (sig, our_cell)\n    r = _LEAVES.get(k)\n    if r is None:\n        r = _LEAVES[k] = (_leaf(cx, A1, B1, our_cell, turn), cx.last_reply)\n",
    "    k = (sig, our_cell, real)\n    r = _LEAVES.get(k)\n    if r is None:\n        r = _LEAVES[k] = (_leaf(cx, A1, B1, our_cell, turn, real), cx.last_reply)\n")
rep("def _leaf(cx, A1, B1, our_cell, turn):\n", "def _leaf(cx, A1, B1, our_cell, turn, real=None):\n")
rep("    oth = others_exact(cx, A1, our_cell) if EXACT_OTHERS else others_threat(cx, A1, our_cell)\n    if oth > 0:\n        a['life'] -= min(a['life'], oth)\n",
    "    oc = our_cell if real is None else real          # after a swap: the cell we really stand on\n"
    "    oth = others_exact(cx, A1, oc) if EXACT_OTHERS else others_threat(cx, A1, oc)\n    if oth > 0:\n        a['life'] -= min(a['life'], oth)\n")

rep("        A1, B1, c1, dealt, sim = r\n        is_setup = groups[gi] == 'nuke_setup'\n",
    "        A1, B1, c1, dealt, sim = r\n"
    "        if HUNT_N and FFA_N[0] > HUNT_N and groups[gi] in ('jump', 'inv') and B1['life'] > 0:\n"
    "            continue               # many leeks alive: teleportation and inversion are kept for a kill\n"
    "        is_setup = groups[gi] == 'nuke_setup'\n")

# ---- executor: a failed teleport / swap ends the plan (its next steps were aimed from the other cell) ----------
rep("                r = m.useChipOnCell(it.obj, tgt)\n            trace.append('%s:%s' % (it.name[:6], r))\n",
    "                r = m.useChipOnCell(it.obj, tgt)\n            trace.append('%s:%s' % (it.name[:6], r))\n"
    "            if it.special and (r is None or r <= 0):\n"
    "                trace.append('stop')\n"
    "                break\n")

# ---- turn: the teleport kill target ---------------------------------------------------------------------------
rep("        B = snapshot(enemy, theirs)\n        w = m.weapon\n",
    "        B = snapshot(enemy, theirs)\n"
    "        if TELE_KILL and not boss:\n"
    "            try:\n"
    "                alt = tele_kill_target(A, B, enemy, theirs, m)\n"
    "                if alt is not None:\n"
    "                    log('V10J T%d teleport kill target %s (life %d, power %d) instead of %s' % (\n"
    "                        Fight.turn, alt.name, alt.life or 0, alt.power or 0, enemy.name))\n"
    "                    enemy = alt; B = snapshot(enemy, theirs)\n"
    "            except Exception as ex:\n"
    "                log('V10 tele error ' + type(ex).__name__ + ': ' + str(ex)[:200])\n"
    "        w = m.weapon\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
