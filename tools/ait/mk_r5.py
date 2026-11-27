"""mk_r5.py <base (r5a lineage)> <out> [NAME=value ...]: round 5 (4 v 4, one AI per side) fixes from warm-up 1 (2026-11-27).

Warm-up 1 (r5a, 13 saved fights): enemy lightning bulbs dealt 9,342 damage to us (7,368 in one loss to a top-12
team, more than its four leeks); top teams summon ~3 a fight, we never do (SUMMON_CHIPS = round-2 bulbs only, cast
with the TP the plan leaves, and a bulb costs 16 of 20 TP). Our poisoner casts lightninger 8.3 a fight and the
revoked_m_laser 0.8; top poisoners 6.5 (8,258 poison on us in the loss to baali).

SUM_PRE      attack bulbs (lightning_bulb) join SUMMON_CHIPS and are cast BEFORE the plan whenever ready, with an
             enemy leek within SUM_PRE_D cells; the plan then plays the TP left.
BULB_COLLAR  False: the summon-only buff loop skips collar (a WIS buff: our attack bulbs do not heal).
SUMMON_W     enemy summons weigh by what they can do per turn (existing code, off on the ladder): a lightning bulb
             ~1.0-1.5 of a leek instead of the flat 0.5.
BULB_FOCUS   enemy summons whose summon_weight >= BULB_FOCUS_MIN can be the team focus (score = effective HP /
             reach / weight, like the leeks).
HEAL_WPN     heal-only single-target weapons (explorer_rifle: 78 heal x WIS, range 7-9, 2 a turn) join the support
             step like heal chips (pre-search when worth more per TP than our attacks, after the plan with TP left);
             the weapon switch is paid, never fired on an enemy. Unused in warm-up 1 by builds 1-3.
HEAL_WPN_WIS only leeks whose own WIS (buffs left out) is at least this: the WIS 339 healer. On the WIS 164 light
             healer the rifle took the katana's TP (20 official tests vs the top 20: its leek damage 407 vs their 1,265).
POIS_K       multiplies the plan's poison terms (queued poison in the damage score and the lasting term); 1.0 = r5a.
Switches: SUM_PRE=True SUM_PRE_D=14 BULB_COLLAR=False SUMMON_W=True BULB_FOCUS=True BULB_FOCUS_MIN=0.8 POIS_K=1.0 HEAL_WPN=True
          HEAL_WPN_WIS=250"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(SUM_PRE='True', SUM_PRE_D='14', BULB_COLLAR='False', SUMMON_W='True', BULB_FOCUS='True',
          BULB_FOCUS_MIN='0.8', POIS_K='1.0', HEAL_WPN='True', HEAL_WPN_WIS='250')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:90])
    src = src.replace(a, b)


# --- switches
rep("SUMMON_W = False\n", "SUMMON_W = %(SUMMON_W)s\n" % sw)
rep("SUMMON_CHIPS = ('fire_bulb', 'iced_bulb', 'rocky_bulb')",
    "SUM_PRE = %(SUM_PRE)s          # attack bulbs cast before the plan when ready (round 5: lightning bulb)\n"
    "SUM_PRE_D = %(SUM_PRE_D)s          # ... with an enemy leek within this many cells\n"
    "SUM_PRE_CHIPS = ('lightning_bulb',)\n"
    "BULB_COLLAR = %(BULB_COLLAR)s      # collar (WIS) on our bulbs: only for healing bulbs\n"
    "SUMMON_CHIPS = ('fire_bulb', 'iced_bulb', 'rocky_bulb') + (SUM_PRE_CHIPS if SUM_PRE else ())" % sw)
rep("            ch = chips.get(n)\n            if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):\n                continue\n            try:\n                if m.canUseChip(ch, b)",
    "            ch = chips.get(n)\n            if n == 'collar' and not BULB_COLLAR:\n                continue\n"
    "            if ch is None or (ch.currentCooldown or 0) > 0 or (ch.cost or 99) > (m.tp or 0):\n                continue\n            try:\n                if m.canUseChip(ch, b)")

# --- SUM_PRE: summon before the plan (after the pre-search support step)
rep("def summon_try(enemy):\n", '''def summon_pre(enemy):
    """SUM_PRE: an attack bulb that is ready is summoned before the plan (it costs most of our TP)."""
    if not SUM_PRE or enemy is None:
        return ''
    try:
        m = me(); chips = my_chips()
        ready = [n for n in SUM_PRE_CHIPS if chips.get(n) is not None and (chips[n].currentCooldown or 0) == 0
                 and (chips[n].cost or 99) <= (m.tp or 0)]
        if not ready or m.cell is None:
            return ''
        foes = [e for e in Fight.getAliveEnemies() if not e.summoned and e.cell is not None and (e.life or 0) > 0]
        if not foes or min(dist(m.cell.id, e.cell.id) for e in foes) > SUM_PRE_D:
            return ''
        s = summon_phase(enemy)
        return (' | presum: ' + s) if s else ''
    except Exception as ex:
        log('V10 summon error ' + type(ex).__name__ + ': ' + str(ex)[:200])
        return ''


def summon_try(enemy):
''')
rep("""            if sup_pre:
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
""", """            if sup_pre:
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
        if SUM_PRE and not boss:
            _sp = summon_pre(enemy)
            if _sp:
                sup_pre += _sp
                mine = [x for x in Fight.getAliveAllies()]
                _GEO.clear(); _GEO_E.clear()
                ALLY_ENTS[:] = [(x.cell.id, bool(x.summoned)) for x in mine if x.id != me().id and x.cell is not None]
""")

# --- BULB_FOCUS: dangerous enemy summons can be the team focus
rep("def focus_enemy():\n", '''BULB_FOCUS = %(BULB_FOCUS)s       # enemy attack summons can be the team focus
BULB_FOCUS_MIN = %(BULB_FOCUS_MIN)s     # ... when summon_weight (their damage per turn x 3 / life) is at least this


def focus_enemy():
''' % sw)
rep("""    if len(mine) <= 1 or len(foes) <= 1:
        return main_enemy()
    if TUR_NEAR and ET[0] is not None:""", """    if len(mine) <= 1 or len(foes) <= 1:
        return main_enemy()
    bw = {}
    if BULB_FOCUS:
        for e in Fight.getAliveEnemies():
            try:
                if e.summoned and e.cell is not None and (e.life or 0) > 0:
                    w_ = summon_weight(e)
                    if w_ is not None and w_ >= BULB_FOCUS_MIN:
                        bw[e.id] = w_; foes.append(e)
            except Exception:
                pass
    if TUR_NEAR and ET[0] is not None:""")
rep("""        sc = eff / (1.0 + 0.5 * reach) / (1.0 + dmg / 1000.0)
        if e.id == ET[0]:""", """        sc = eff / (1.0 + 0.5 * reach) / (1.0 + dmg / 1000.0)
        if e.id in bw:
            sc /= max(0.5, bw[e.id])
        if e.id == ET[0]:""")

# --- POIS_K: weight of queued poison in the plan's damage
rep("    return d + (t['burn'] - T['burn']) + 0.55 * (t['pf'] - T['pf']) + 2.0 * shk + denied + stripped\n",
    "    return d + (t['burn'] - T['burn']) + 0.55 * POIS_K * (t['pf'] - T['pf']) + 2.0 * shk + denied + stripped\n")
rep("        lasting = 0.5 * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n",
    "        lasting = 0.5 * POIS_K * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n")
rep("SUMMON_TURNS = 3.0\n", "SUMMON_TURNS = 3.0\nPOIS_K = %(POIS_K)s           # weight of queued poison in plan damage (round 5: poison beats the healers)\n" % sw)
# --- HEAL_WPN: heal-only weapons in the support step
rep("""        out.append(it)
    return out


def sup_cands(""", """        out.append(it)
    if HEAL_WPN and base_wis(m) >= HEAL_WPN_WIS:
        for w in (m.weapons or []):
            if w is None:
                continue
            it = Item(w, True, m.id)
            if it.area != 1 or not it.types or not it.types <= {E_HEAL}:
                continue
            if not any(((e[4] if e[4] is not None else 31) & T_ALLY) for e in it.effects):
                continue
            out.append(it)
    return out


def sup_cands(""")
rep("def sup_items(m):\n", '''HEAL_WPN = %(HEAL_WPN)s        # heal-only weapons (explorer_rifle) heal allies in the support step
HEAL_WPN_WIS = %(HEAL_WPN_WIS)s      # ... only for leeks whose own WIS (buffs left out) is at least this


def base_wis(m):
    w = m.wisdom or 0
    try:
        for e in (m.effects or []):
            if e.type in (E_BUFF_WIS, E_RAW_WIS):
                w -= e.value or 0
    except Exception:
        pass
    return w


def sup_items(m):
''' % sw)
rep("v_self = sup_value(it, m, m, foes, my_d, T_CASTER) if (pre and it.self_cast and it.fx_self) else 0.0",
    "v_self = sup_value(it, m, m, foes, my_d, T_CASTER) if (pre and it.self_cast and it.fx_self and not it.weapon) else 0.0")
rep("""        try:
            if a is not None:
                if not m.canUseChip(it.obj, a):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useChip(it.obj, a)""", """        try:
            if it.weapon:
                if m.weapon is None or m.weapon.id != it.id:
                    if (m.tp or 0) < it.cost + 1:
                        its = [x for x in its if x.id != it.id]; continue
                    m.setWeapon(it.obj)
                if a is None or not m.canUseWeapon(a, it.obj):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useWeapon(a)
            elif a is not None:
                if not m.canUseChip(it.obj, a):
                    its = [x for x in its if x.id != it.id]; continue
                r = m.useChip(it.obj, a)""")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
