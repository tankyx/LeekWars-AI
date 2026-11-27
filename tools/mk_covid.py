"""mk_covid.py <base file (V10/ab/dep7_payou.py lineage)> <out file> [NAME=value ...]: covid's spread, antidotes and
shackle cleanses in the plan simulator (owner 2026-11-25, after fight 54929745: Payou died of its own covid).

Measured on Payou's last 60 solo fights: covid cast in 56, back on Payou in 30 (about 2,000 damage each, 37% of all
the damage taken in those fights); our antidote cast after the infection in 2 of 31. Fight 54929745: reply predicted
0 after 4 shackles, the enemy cast manumission and hit for 1,289; its antidote wiped our poison 3 times (15,441 queued,
9,754 landed).

COV_DIST       where the enemy ends its turn is not something the reply model predicts well (first local test: more
               infections with the spread than without). Measured on 51 real enemy turns that ended with our covid
               on them and none on us: we were infected after 63% of those started within 2 cells of us, 42% at
               3-5 cells, 0 of 4 beyond. The leaf puts that share of the poison on us (COV_P), the plan pays the
               same expectation up front (as it is paid for the poison queued on them), and removing our own poison
               is credited the same way. With our antidote ready next turn an infection costs 2 ticks, not 7.
COVID_SPREAD   engine Entity.endTurn: an effect with a propagation part (covid: effect 43, radius 2) is copied, at the
               END of its carrier's turn, to every entity within the radius that does not carry it - the caster
               included. The simulator now knows who carries one (`cov` on a side: per-turn value, turns, radius):
               end of our turn = ours reaches the enemy within the radius; end of their reply = theirs reaches us
               (their end cell within the radius of ours, unless their antidote took it).
SELF_ANTIDOTE  an antidote clears the poison of its target in the simulator (it only counted its small heal), and
               gets its own plan prefix once SELF_ANTI_MIN poison (HP) is queued on us.
ANTI_LAST      their antidote ready and enough poison queued for them to spend it: the plan credit for the poison we
               queue is the next tick only (it lands before they can act), not half of the whole queue.
SHK_CLEANSE    their remove-shackles chip (manumission) ready: shackled for more TP than it costs (or CLEANSE_MP MP),
               they cast it first - every shackle goes, the chip's TP comes off their reply. Packs without
               shackle-only items are added to the plans on those turns.
COVID_HOLD     their antidote ready: poison chips with a cooldown of HOLD_CD or more (covid: cooldown 7, 7 turns) are held
               back that turn - the cheaper poisons go first, the antidote takes them, covid lands while it is on
               cooldown (4 turns). An enemy seen keeping a ready antidote through its turn with ANTIDOTE_TRIGGER of
               poison on it is not a user: its antidote is ignored until it casts one (`anti_watch`).
Switches: COVID_SPREAD=True SELF_ANTIDOTE=True SELF_ANTI_MIN=200 ANTI_LAST=True SHK_CLEANSE=True CLEANSE_MP=3
          COVID_HOLD=False HOLD_CD=5 COV_DIST=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(COVID_SPREAD='True', SELF_ANTIDOTE='True', SELF_ANTI_MIN='200', ANTI_LAST='True', SHK_CLEANSE='True', CLEANSE_MP='3',
          COVID_HOLD='False', HOLD_CD='5', COV_DIST='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# ---- switches + helpers ---------------------------------------------------------------------------------------
rep("ANTIDOTE_TRIGGER = 250   # queued poison (HP) at which a rational enemy spends its antidote\n",
    '''ANTIDOTE_TRIGGER = 250   # queued poison (HP) at which a rational enemy spends its antidote
E_PROPAG = 43            # propagation (covid): the item's effect copies itself around its carrier at the end of its turn
COVID_SPREAD = %(COVID_SPREAD)s      # the simulator knows who carries a propagating poison and where it spreads
SELF_ANTIDOTE = %(SELF_ANTIDOTE)s     # an antidote clears its target's poison in the simulator; own plan prefix when poisoned
SELF_ANTI_MIN = %(SELF_ANTI_MIN)s      # ... once this much poison (HP) is queued on us
ANTI_LAST = %(ANTI_LAST)s         # their antidote ready + enough poison queued: plan credit for queued poison = the next tick only
SHK_CLEANSE = %(SHK_CLEANSE)s       # their remove-shackles chip ready: a shackled enemy casts it before it replies
CLEANSE_MP = %(CLEANSE_MP)s           # ... shackled for more TP than the chip costs, or for this many MP
SHK_TYPES = {17, 18, 19, 24, 47}    # MP / TP / strength / magic / agility shackles
COVID_HOLD = %(COVID_HOLD)s       # their antidote ready: long-cooldown poison chips wait for it to be on cooldown
HOLD_CD = %(HOLD_CD)s              # ... poison chips with at least this cooldown
ANTI_OBS = {'eid': None, 'uses': 0, 'skips': 0, 'ready': False}     # does the focus spend its antidote?
HOLD_IDS = []            # this turn: the poison chips held back


def anti_watch(B):
    """Once per our turn. An antidote on cooldown: they cast it. An antidote that was ready at our last turn and
    still is, while they kept ANTIDOTE_TRIGGER of poison through their own turn: they do not spend it."""
    o = ANTI_OBS
    if o['eid'] != B.get('id'):
        o['eid'] = B.get('id'); o['uses'] = 0; o['skips'] = 0; o['ready'] = False
    anti = [it for it in B['items'] if not it.weapon and E_ANTIDOTE in it.types]
    if not anti:
        o['ready'] = False
        return
    cd = min(it.current_cooldown() for it in anti)
    tick = B['groups'].get('poison', 0)
    if cd > 1:
        o['uses'] += 1
    elif o['ready'] and tick > 0 and B['pf'] + tick >= ANTIDOTE_TRIGGER:
        o['skips'] += 1
    o['ready'] = cd <= 1


def cov_ours(A1, B1, our_cell):
    """End of our turn: a propagating poison we carry is copied to the enemy within its radius, unless it carries
    it already. Returns (A1, B1) - B1 a copy when it changed."""
    cv = A1.get('cov')
    if cv is None or B1.get('cov') is not None or B1['life'] <= 0 or dist(our_cell, B1['cell']) > cv[2]:
        return A1, B1
    B2 = copy_side(B1)
    g_add(B2, E_POISON, cv[0]); B2['pf'] += cv[0] * cv[1]; B2['cov'] = cv
    return A1, B2


COV_DIST = %(COV_DIST)s
COV_P = ((2, 0.6), (5, 0.4))     # distance to the carrier when its turn starts -> share of those turns that end with us infected


def cov_p(d):
    if not COV_DIST:
        return 1.0 if d <= 2 else 0.0
    for lim_, p_ in COV_P:
        if d <= lim_:
            return p_
    return 0.0


def cov_turns(cx, A1, cv):
    """Turns an infection costs us: 2 with our antidote ready at our next turn (1 tick lands, then it goes), else all."""
    if cx is not None and cx.a_anti is not None and cx.a_anti not in A1.get('used', ()):
        return min(2, cv[1])
    return cv[1]


def cov_theirs(cx, A1, a, b, our_cell, ec, d_start):
    """End of their turn: the propagating poison they still carry (their antidote did not take it) is copied to us
    when they end within its radius of us and we do not carry it - weighted by how often that happens from the
    distance their turn starts at (or the reply's own end cell when that is nearer)."""
    cv = b.get('cov')
    if cv is None or b['life'] <= 0 or a.get('cov') is not None:
        return
    p = cov_p(min(d_start, dist(our_cell, ec)))
    if p <= 0:
        return
    g_add(a, E_POISON, p * cv[0]); a['pf'] += p * cv[0] * cov_turns(cx, A1, cv)
    if p >= 1.0:
        a['cov'] = cv


def cov_of(effs):
    """The propagating poison among live effects: (per-turn value, the item's full duration, radius) or None."""
    for e in effs:
        if e.type != E_POISON:
            continue
        try:
            it_ = e.item
            fs_ = (it_.features or []) if it_ is not None else []
            r_ = max([int(f.minValue or 0) for f in fs_ if f.type == E_PROPAG] + [0])
            if r_ > 0:
                return (float(e.value or 0), max([int(f.turns or 0) for f in fs_ if f.type == E_POISON] + [1]), r_)
        except Exception:
            return None
    return None
''' % sw)

# ---- who carries a propagating poison -------------------------------------------------------------------------
rep("        self.is_si = E_SUPERINF in types\n",
    "        self.is_si = E_SUPERINF in types\n"
    "        self.propag = max([int(e[1] or 0) for e in self.effects if e[0] == 43] + [0])    # covid: spread radius\n")
rep("            'weapon': (ent.weapon.id if ent.weapon is not None else -1), 'amputated': amp, 'invincible': inv}\n",
    "            'weapon': (ent.weapon.id if ent.weapon is not None else -1), 'amputated': amp, 'invincible': inv,\n"
    "            'cov': cov_of(effs) if COVID_SPREAD else None}\n")
rep("        elif t == E_POISON and T is not C:\n"
    "            p = a * (1 + max(0, cur['magic']) / 100.0) * pw * cf\n"
    "            g_add(T, t, p); T['pf'] += p * max(1, turns)\n",
    "        elif t == E_POISON and T is not C:\n"
    "            p = a * (1 + max(0, cur['magic']) / 100.0) * pw * cf\n"
    "            g_add(T, t, p); T['pf'] += p * max(1, turns)\n"
    "            if COVID_SPREAD and it.propag:\n"
    "                T['cov'] = (p, max(1, turns), it.propag)\n"
    "        elif t == E_ANTIDOTE and SELF_ANTIDOTE:\n"
    "            # antidote: every poison on its target goes (flags: allies and the caster only)\n"
    "            X = C if T is C else T\n"
    "            X['groups']['poison'] = 0.0; X['pf'] = 0.0; X['cov'] = None\n")

# ---- the spread in the leaf -----------------------------------------------------------------------------------
rep("    a, b, ec = enemy_reply(cx, A1, B1, our_cell)\n    if READY_ON:\n        # cooldowns at the start of our next turn: what our plan and their reply used\n",
    "    if COVID_SPREAD:\n"
    "        A1, B1 = cov_ours(A1, B1, our_cell)\n"
    "    a, b, ec = enemy_reply(cx, A1, B1, our_cell)\n"
    "    if COVID_SPREAD:\n"
    "        cov_theirs(cx, A1, a, b, our_cell, ec, dist(our_cell, B1['cell']))\n"
    "    if READY_ON:\n        # cooldowns at the start of our next turn: what our plan and their reply used\n")
rep("                    sig = (state_sig(A1), state_sig(B1), B1['cell'], bool(B1.get('unheal')), bool(B1.get('amputated')),\n"
    "                           A1.get('used') if READY_ON else None)\n",
    "                    sig = (state_sig(A1), state_sig(B1), B1['cell'], bool(B1.get('unheal')), bool(B1.get('amputated')),\n"
    "                           A1.get('used') if READY_ON else None, A1.get('cov') is not None, B1.get('cov') is not None)\n")

# ---- their antidote, their shackle cleanse --------------------------------------------------------------------
rep("        b['groups']['poison'] = 0.0; b['pf'] = 0.0\n        anti_cost = it.cost\n",
    "        b['groups']['poison'] = 0.0; b['pf'] = 0.0; b['cov'] = None\n        anti_cost = it.cost\n")
rep("        self.b_antidote = [it for it in B0['items'] if not it.weapon and it.current_cooldown() <= 1\n"
    "                           and E_ANTIDOTE in it.types]\n",
    "        self.b_antidote = [it for it in B0['items'] if not it.weapon and it.current_cooldown() <= 1\n"
    "                           and E_ANTIDOTE in it.types]\n"
    "        if COVID_HOLD and self.b_antidote and ANTI_OBS['eid'] == B0.get('id') and ANTI_OBS['skips'] >= 1 and not ANTI_OBS['uses']:\n"
    "            self.b_antidote = []       # seen keeping a ready antidote while poisoned: not a user until it casts one\n"
    "        self.b_cleanse = [it for it in B0['items'] if not it.weapon and it.current_cooldown() <= 1\n"
    "                          and E_REMOVE_SHK in it.types] if SHK_CLEANSE else []\n"
    "        self.a_anti = next((it.id for it in A0['items'] if not it.weapon and E_ANTIDOTE in it.types and it.current_cooldown() <= 1), None)\n")
rep("    tp = max(0, int(B0['tp_live'] - SHK_TP_W * max(0.0, d_tp) - min(0.0, d_tp) - anti_cost)); mp = max(0, int(B0['mp_live'] - d_mp))\n",
    "    tp = max(0, int(B0['tp_live'] - SHK_TP_W * max(0.0, d_tp) - min(0.0, d_tp) - anti_cost)); mp = max(0, int(B0['mp_live'] - d_mp))\n"
    "    if SHK_CLEANSE and cx.b_cleanse:\n"
    "        # their remove-shackles chip (manumission) is ready: shackled for more than it costs, they cast it first -\n"
    "        # every shackle on them goes (those of our earlier turns too), its TP comes off the reply\n"
    "        cl = cx.b_cleanse[0]; g_ = b['groups']\n"
    "        if max(0.0, g_['shk_tp']) > cl.cost or max(0.0, g_['shk_mp']) >= CLEANSE_MP:\n"
    "            tp = max(0, int(B0['tp_live'] + max(0.0, B0['groups']['shk_tp']) - cl.cost - anti_cost + tp_gain(cl, b)))\n"
    "            mp = max(0, int(B0['mp_live'] + max(0.0, B0['groups']['shk_mp'])))\n"
    "            d_str = -max(0.0, B0['groups']['shk_str'])\n"
    "            for k_ in ('shk_tp', 'shk_mp', 'shk_str', 'shk_mag', 'shk_agi'):\n"
    "                g_[k_] = 0.0\n")

# ---- plan credit for queued poison when their antidote is ready -----------------------------------------------
rep("        lasting = 0.5 * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n",
    "        d_pf = B1['pf'] - B['pf']\n"
    "        if ANTI_LAST and d_pf > 0 and cx.b_antidote and B1['pf'] >= ANTIDOTE_TRIGGER:\n"
    "            # their antidote is ready and enough is queued for them to spend it: only the next tick lands\n"
    "            d_pf = min(d_pf, 2.0 * max(0.0, B1['groups'].get('poison', 0) - B['groups'].get('poison', 0)))\n"
    "        lasting = 0.5 * d_pf + max(0.0, B1['burn'] - B['burn'])\n")

rep("            if self_lost > 0:\n                v -= k_aggr * self_lost / a_max\n            if hot_gain > 0:\n",
    "            if self_lost > 0:\n                v -= k_aggr * self_lost / a_max\n"
    "            if COVID_SPREAD and COV_DIST:\n"
    "                cvb = B1.get('cov')\n"
    "                pc_ = cov_p(de) if (cvb is not None and B1['life'] > 0) else 0.0\n"
    "                if pc_ > 0 and A1.get('cov') is None:\n"
    "                    # ending this near a covid carrier: the expected poison on us, paid like the poison we queue is credited\n"
    "                    v -= k_aggr * 0.5 * pc_ * cvb[0] * cov_turns(cx, A1, cvb) / a_max\n"
    "                if A1['pf'] < A['pf']:\n"
    "                    # our own poison removed (antidote): credited, less what a carrier this near gives back\n"
    "                    v += k_aggr * 0.5 * (A['pf'] - A1['pf']) * (1.0 - pc_) / a_max\n"
    "            if hot_gain > 0:\n")

# ---- plans: antidote prefix, packs without shackle-only items -------------------------------------------------
rep("    if shields:\n        prefixes.append([('use', it, cell0) for it in shields[:2]])\n    if HOT_PREFIX:\n",
    "    if shields:\n        prefixes.append([('use', it, cell0) for it in shields[:2]])\n"
    "    if SELF_ANTIDOTE and A['pf'] >= SELF_ANTI_MIN:\n"
    "        anti = [it for it in selfish if E_ANTIDOTE in it.types][:1]\n"
    "        if anti:\n"
    "            prefixes.append([('use', anti[0], cell0)])\n"
    "            if best_heal and anti[0] not in best_heal:\n"
    "                prefixes.append([('use', it, cell0) for it in anti + best_heal])\n"
    "    if HOT_PREFIX:\n")
rep("            for key in ('ratio', 'raw', 'weapons', 'dp'):\n"
    "                att = packed(c, key, tp0 - pre_cost)\n"
    "                base = pre + mv(c) + at(att, ecell)\n"
    "                add(base, gi)\n",
    "            if SHK_CLEANSE and cx.b_cleanse:\n"
    "                # they can cleanse shackles this turn: also the best pack without shackle-only items\n"
    "                ns_ = [it for it in offensive if it.harms or not (it.types & SHK_TYPES)]\n"
    "                if len(ns_) < len(offensive):\n"
    "                    att = pack(c, ecell, ns_, tp0 - pre_cost, weapon0, vals, 'ratio', tag='ns')\n"
    "                    if att:\n"
    "                        add(pre + mv(c) + at(att, ecell), gi)\n"
    "            for key in ('ratio', 'raw', 'weapons', 'dp'):\n"
    "                att = packed(c, key, tp0 - pre_cost)\n"
    "                base = pre + mv(c) + at(att, ecell)\n"
    "                add(base, gi)\n")

rep("    offensive = [it for it in items if it.offensive and not it.special and it.current_cooldown() == 0 and not it.is_si]\n"
    "    ready_self = [it for it in items if it.self_cast and not it.special and it.current_cooldown() == 0]\n"
    "    selfish = [it for it in ready_self if useful_now(it, A, B, cx)]\n",
    "    offensive = [it for it in items if it.offensive and not it.special and it.current_cooldown() == 0 and not it.is_si]\n"
    "    if COVID_HOLD:\n"
    "        del HOLD_IDS[:]\n"
    "        if cx.b_antidote:\n"
    "            HOLD_IDS.extend(it.id for it in offensive if not it.weapon and E_POISON in it.types and it.cooldown >= HOLD_CD)\n"
    "            if HOLD_IDS:\n"
    "                offensive = [it for it in offensive if it.id not in HOLD_IDS]\n"
    "    ready_self = [it for it in items if it.self_cast and not it.special and it.current_cooldown() == 0]\n"
    "    selfish = [it for it in ready_self if useful_now(it, A, B, cx)]\n")
rep("    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si], key=lambda i: -i.cost)\n",
    "    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si and not (COVID_HOLD and i.id in HOLD_IDS)], key=lambda i: -i.cost)\n")
rep("        B = snapshot(enemy, theirs)\n",
    "        B = snapshot(enemy, theirs)\n"
    "        if COVID_HOLD:\n"
    "            try:\n"
    "                anti_watch(B)\n"
    "            except Exception as ex:\n"
    "                log('V10 anti error ' + type(ex).__name__ + ': ' + str(ex)[:120])\n")

# ---- one log line when any of it is in play -------------------------------------------------------------------
rep("        k_search = cpu_ms()\n        cxl = LAST_CX\n",
    "        k_search = cpu_ms()\n        cxl = LAST_CX\n"
    "        if cxl is not None and (A.get('cov') or B.get('cov') or cxl.b_antidote or cxl.b_cleanse):\n"
    "            log('V10C T%d covid on us %s, on them %s | their antidote ready %d (casts seen %d, kept %d), cleanse ready %d | poison queued on us %.0f, on them %.0f | held %d' % (\n"
    "                Fight.turn, ('%.0f' % A['cov'][0]) if A.get('cov') else '-', ('%.0f' % B['cov'][0]) if B.get('cov') else '-',\n"
    "                len(cxl.b_antidote), ANTI_OBS['uses'], ANTI_OBS['skips'], len(cxl.b_cleanse), A['pf'], B['pf'], len(HOLD_IDS)))\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
