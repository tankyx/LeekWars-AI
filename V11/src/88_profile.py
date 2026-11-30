# ---- 88_profile: V11 profiles + fight context (ONE table; see V11/README.md) ---------------------------------
# Every switch's file default is the ladder (main) value: with no layer applied this file plays V10/ab/lad_main_so.py.
# Once per module load, at the top of the first turn() (before refresh_budget), the layers are merged in this order
# and applied in one go, then bind_dispatch() re-binds what the module bound at load time:
#   ladder defaults < mode (garden Fight.type in MODE_TYPES) < AI tournament (origin x shape) < leek (own leeks)
# The leek layer never applies in AI tournaments (names are anonymised there and the build is imposed).
# A fix = a switch (ladder value as its default) + its values in PROFILES below - never a new patch script.
FORCE_PROFILE = None    # local tests: 'main' | 'gt' | 'payou' | 'ait' (= 'ait_r5') | 'farmer' | 'team' | 'br' | 'war' | 'chest'
FORCE_CONTEXT = None    # rigs: dict merged into the detected context before the layers are chosen, e.g. {'origin': 'ait'}
RIG_AIT = False         # server test-scenario rigs (Fight.context 0): a mirror-build fight counts as an AI tournament
SMALL_LVL = 100         # AI tournaments with our leek below this level add the 'ait_small' layer (kit-derived, any round)

MODE_TYPES = (1, 2, 3, 5, 6)     # garden fights that play the AI-tournament code: farmer, team, battle royale, war, chest hunt
MODE_NAMES = {1: 'farmer', 2: 'team', 3: 'br', 5: 'war', 6: 'chest'}
LEEK_IDS = {129288: 'gt', 129296: 'payou'}        # Fight.me.leekID -> leek layer (GTGabi, Payou); everyone else: main
LEEK_NAMES = {'GTGabi': 'gt', 'Payou': 'payou'}   # fallback when leekID is unreadable
PROFILE_ALIAS = {'gtgabi': 'gt', 'ait_r5': 'ait', 'r5': 'ait', 'ladder': 'main'}
PROFILES = {
    # -- mode layer: garden fights of MODE_TYPES (tools/v10_modes.py MODE_SW, ladder files since 2026-11-26)
    'mode': {'AIR_SWING': True, 'CHEST_W': 4.0, 'CHIP_AIM': True, 'COLD_FRAC': 0.60, 'EXACT_OTHERS': 2, 'FF': True, 'FFA': True, 'FFA_FOCUS': True, 'GRAPPLE': True, 'HEAL_TARGET': True, 'HUNT_N': 3, 'INV_ON': True, 'JUMP_REACH': True, 'KILL_POW': 1.0, 'MULTI_TARGET': 0, 'RAW_HEAL': True, 'SELF_ORDER': True, 'SUMMONS': True, 'SUPPORT': True, 'TELE_FLEE': True, 'TELE_KILL': True, 'TURRET_W': 3.0, 'TUR_FORCE': 40, 'TUR_LATE': 20, 'TUR_WALK': True, 'WARM_FRAC': 0.85, 'WIDE_ENDS': False},
    # garden team fights: level-100 turret (10,000 life, STR 4,000) - turret focus not validated there, stays off
    'mode_2': {'TURRET_W': 1.0, 'TUR_FORCE': 0, 'TUR_LATE': 9999, 'TUR_WALK': False},
    # -- AI tournament layer (imposed builds): round 5 = V10/ab/ait_r5c.py, used for every tournament shape
    'ait': {'AIR_SWING': True, 'BLASER': True, 'BULB_COLLAR': False, 'BULB_FOCUS': True, 'BULB_FOCUS_MIN': 0.8,
            'CHEST_W': 0, 'CHIP_AIM': True, 'COLD_FRAC': 0.6, 'DRIP_FIRST': True, 'DRIP_NEAR': 8, 'DRIP_SUP': True,
            'EXACT_OTHERS': 2, 'FF': True, 'FF_HEAL': True, 'FFA': True, 'FFA_FOCUS': True, 'GRAPPLE': True,
            'GRAP_MIN_D': 2, 'HEAL_TARGET': True, 'HEAL_WPN': True, 'HEAL_WPN_WIS': 0, 'HUNT_N': 3, 'INV_ON': True,
            'JUMP_REACH': True, 'KILL_POW': 1.0, 'MULTI_TARGET': 0, 'POIS_K': 1.0, 'RAW_HEAL': True,
            'SELF_ORDER': True, 'SUMMONS': True, 'SUMMON_W': True, 'SUM_PRE': True, 'SUM_PRE_D': 14,
            'SUPPORT': True, 'TELE_FLEE': True, 'TELE_KILL': True, 'TURRET_W': 3.0, 'TUR_FORCE': 0, 'TUR_LATE': 20,
            'TUR_NEAR': True, 'TUR_WALK': True, 'WARM_FRAC': 0.85, 'WIDE_ENDS': False},
    # per tournament shape, on top of 'ait' (empty = 'ait' as is): squad = 4 v 4 one AI per side (round 5),
    # ffa = free-for-all (round 3), team_turret = 6 v 6 with turrets (round 4), team_mixed = 8 v 8, duel = 1 v 1
    # duel: round 13's kit grew to 25 chips on 2026-11-30 and every warm turn then ran to the 0.85 stop (10.2M ops at
    # level 206): watchdog cuts in 13 of 16 fights vs buffer / turtle (one cut = AI off for the rest of the fight).
    # 0.50 (6.0M ops): cuts 2 / 16 vs buffer + turtle; 0.30 (3.6M): 0 / 16, same results (0-15-1, draws on heals)
    # HEAL_W 1.0: round 13 night 1 (100 fights, 6,974 crawled) we healed 0.8 TP a turn against 2.6 for the top 10 and
    # were out-healed 121 to 61 life a turn, while our buffs took 3.0 TP a turn. A/B on the night-2 template (13c,
    # life 2497 / STR 389 / MAG 399): mirror vs the live build 15-9 over 24 fights, buffer + turtle unchanged
    # (0-16-0 draws either way), kiter + sniper 8-0 both arms, 0 cuts 0 errors; HEAL_W 0.5 was 4-4. = ait_small's 1.0.
    'ait_squad': {}, 'ait_ffa': {}, 'ait_team_turret': {}, 'ait_team_mixed': {},
    # LEFTOVER_NET (2026-11-30, night-2 template 13c, n=4 x 3 interleaved rounds): field bot 7-17-0 vs live 3-21-0,
    # kiter + sniper 24-0 / 24-0 (live 47-0-1), head-to-head vs live 10-6, 0 cuts 0 errors. BUFF_SYNC 6-17-1 / 8-8: held
    'ait_duel': {'WARM_FRAC': 0.30, 'HEAL_W': 1.0, 'LEFTOVER_NET': True},
    # small kits (our leek below SMALL_LVL; round 6 = level 10, 11 TP, 207 life): the value net (trained at level 300)
    # is blind to life there. = V10/ab/ait_r6kx.py: r6k (mk_r6: standoff breakers PASSIVE / PASS_PULL / FIRE_PULL,
    # the enemy reply may open with its protein, the reply weighs like our damage) + SHIELD_HOLD + BUFF_SYNC.
    # Interleaved A/B 2026-11-29 (turtle + 9 clones of real opponents, 240 fights an arm): r6kx 0.650, r6k 0.604
    # + HEAL_W 1.0 (heals credited like damage): 0.675 vs 0.646 off, ahead in all 3 rounds; heals 19 -> 37 a fight
    'ait_small': {'PASSIVE': True, 'PASSIVE_N': 3, 'PASS_PULL': 0.03, 'INERT_N': 3, 'FIRE_PULL': 0.03, 'FIRE_IDLE': 8,
                  'REPLY_BUFF': True, 'EXCH_W': 1.0, 'SHIELD_HOLD': True, 'SHIELD_HOLD_W': 0.1, 'BUFF_SYNC': True,
                  'HEAL_W': 1.0},
    # -- leek layer (ladder): GTGabi = V10/ab/lad_gt_so.py (reply bundle), Payou = V10/ab/lad_payou_so.py (covid)
    'gt': {'LIFE_DMG': True, 'SUMMON_W': True, 'BUFF_SYNC': True, 'REPLY_FULL': True, 'REPLY_LOS': True,
           'REPLY_RET_W': 0.3, 'REPLY_CUT': True, 'END_LOCAL': True},
    'payou': {'COVID_SPREAD': True, 'SELF_ANTIDOTE': True, 'ANTI_LAST': True, 'SHK_CLEANSE': True, 'HOT_PREFIX': True,
              'SWORD_AIR': True, 'FIX_RECAST': True, 'SHK_TP_W': 2.0, 'HOT_W': 0.5},
    # main (Kirby54, Zoulman, Cure, godsons): reply reach fixes ("x1", owner 2026-11-27 "prepare it and upload"):
    # line of sight ignores the enemy itself, their walk may use the cell we left, every cell class of their walk.
    # Local A/B (Kirby54 + Zoulman vs rotulet / grinhaire / topac / TheLeaker, 24 fights an arm, plan-line reply):
    # mean error -246 -> -62, misses > 500 35.7% -> 21.9%, damage taken 6,300 -> 5,524, dealt 9,112 -> 8,894
    'main': {'REPLY_LOS': True, 'REPLY_VACATE': True, 'REPLY_FULL': True},
}
CTX = {}                 # detect_context() result, read everywhere instead of re-deriving
PROF = {'set': False, 'layers': (), 'n': 0}
T_SOLO, T_FARMER, T_TEAM, T_BR, T_BOSS, T_WAR, T_CHEST, T_COLOSSUS = 0, 1, 2, 3, 4, 5, 6, 7
C_TEST, C_CHALLENGE, C_GARDEN, C_TOURNAMENT, C_AIT, C_BR = 0, 1, 2, 3, 4, 5


def _cls(e):
    try:
        return type(e).__name__          # Leek / Me / Bulb / Turret / Chest / Mob / Plant
    except Exception:
        return 'Entity'


def _get(obj, name, default=None):
    try:
        v = getattr(obj, name)
        return default if v is None else v
    except Exception:
        return default


def _kit(e):
    """Equipment signature: fixed for the whole fight (level, sorted weapon ids, sorted chip ids)."""
    ws = tuple(sorted(w.id for w in (_get(e, 'weapons', []) or []) if w is not None))
    cs = tuple(sorted(c.id for c in (_get(e, 'chips', []) or []) if c is not None))
    return (_get(e, 'level', 0), ws, cs)


def _boss_kind(mobs):
    b = _get(Fight, 'boss', 0)
    if b in (1, 2, 3):
        return {1: 'nasu', 2: 'fennel', 3: 'pumpkin'}[b]
    names = {_get(e, 'name', '') for e in mobs}
    if 'evil_pumpkin' in names:
        return 'pumpkin'
    if 'graal' in names or names & {'red_crystal', 'blue_crystal', 'yellow_crystal', 'green_crystal'} \
            or any(n.startswith('fennel_') for n in names):
        return 'fennel'
    if any(n.startswith('nasu_') for n in names):
        return 'nasu'
    return 'other'


def kit_role(e):
    """My job in an imposed (or any) build, from what the kit does - never from life / stat values (logged only)."""
    try:
        its = items_of(e)
    except Exception:
        return None
    if any(E_SUMMON in it.types for it in its):
        return 'summoner'
    ally_heal = [it for it in its if any(f[0] in (E_HEAL, E_RAW_ABS, E_ABS_SHIELD) and ((f[4] if f[4] is not None else 31) & T_ALLY)
                                         for f in it.effects)]
    if len(ally_heal) >= 2:
        return 'healer'
    if sum(1 for it in its if E_POISON in it.types) >= 3:
        return 'poisoner'
    if (_get(e, 'strength', 0) + _get(e, 'magic', 0)) < 100:
        return 'tank'
    return 'damage'


def detect_context():
    """Fight context from fight-invariant inputs (a reload after a watchdog cut gives the same answer). Never raises:
    any error leaves the ladder fallback. origin: ladder / test / challenge / garden / event / ait / boss;
    shape: duel / squad / ffa / team_turret / team_mixed / chest_hunt / colossus / boss."""
    if CTX:
        return CTX
    out = {'origin': 'ladder', 'shape': 'duel', 'boss': None, 'ait': False, 'conf': 'fallback',
           'own_team': True, 'turret_killable': False, 'role': None, 'type': None, 'context': None, 'level': None}
    try:
        ftype = _get(Fight, 'type', None)
        fctx = _get(Fight, 'context', None)            # unverified on prod: may be missing -> None
        out['type'] = ftype; out['context'] = fctx
        m = Fight.me
        allies = [e for e in Fight.getAllies() if not _get(e, 'summoned', False)]     # dead included
        enemies = [e for e in Fight.getEnemies() if not _get(e, 'summoned', False)]
        my_leeks = [e for e in allies if _cls(e) in ('Leek', 'Me') or e.id == m.id] or [m]
        foe_leeks = [e for e in enemies if _cls(e) == 'Leek']
        mobs = [e for e in enemies if _cls(e) == 'Mob']
        et = Fight.getEnemyTurret() if ftype == T_TEAM else None
        at = Fight.getAlliedTurret() if ftype == T_TEAM else None
        if ftype == T_BOSS or (mobs and not foe_leeks):
            out.update(origin='boss', shape='boss', boss=_boss_kind(mobs), conf='high')
        else:
            n_my, n_foe = len(my_leeks), len(foe_leeks)
            if ftype == T_BR or (n_my == 1 and n_foe >= 2 and ftype not in (T_CHEST, T_COLOSSUS)):
                shape = 'ffa'
            elif ftype == T_CHEST:
                shape = 'chest_hunt'
            elif ftype == T_COLOSSUS:
                shape = 'colossus'
            elif et is not None or at is not None:
                shape = 'team_turret'
            elif ftype == T_FARMER:
                shape = 'squad'                     # one farmer (one AI file) per side
            elif ftype in (T_TEAM, T_WAR):
                shape = 'team_mixed'                # teammates are other farmers' AIs
            else:
                shape = 'team_mixed' if n_my > 1 else 'duel'
            out['shape'] = shape
            out['own_team'] = shape in ('duel', 'squad', 'ffa')
            # imposed builds: few distinct kits, shared across the sides, one level (never shared kits alone: clones)
            mine_b = {_kit(e) for e in my_leeks}
            foe_b = {_kit(e) for e in foe_leeks}
            all_b = mine_b | foe_b
            levels = {b[0] for b in all_b}
            mirror = (n_foe >= 1 and len(levels) == 1 and bool(mine_b & foe_b) and len(all_b) <= max(1, (n_my + n_foe) // 2))
            neg_ids = all((_get(e, 'leekID', 1) or 1) < 0 for e in my_leeks + foe_leeks)     # temp tournament leeks
            if fctx == C_AIT:
                ait, conf = True, 'high'
            elif fctx in (C_CHALLENGE, C_GARDEN, C_TOURNAMENT, C_BR):
                ait, conf = False, 'high'
            elif fctx == C_TEST:
                ait = bool(RIG_AIT and mirror)
                conf = 'rig' if ait else 'test'
            else:                                   # context unreadable: evidence vote
                ait = bool(mirror and neg_ids)
                conf = 'medium' if ait else 'fallback'
            out['ait'] = ait; out['conf'] = conf
            out['origin'] = 'ait' if ait else {C_TEST: 'test', C_CHALLENGE: 'challenge', C_GARDEN: 'garden',
                                               C_TOURNAMENT: 'event', C_BR: 'garden'}.get(fctx, 'ladder')
            if et is not None and foe_leeks:      # AIT turret 1,161 life vs garden 5,000-10,000 (logged only)
                lives = sorted(_get(e, 'maxLife', 0) for e in foe_leeks)
                out['turret_killable'] = _get(et, 'maxLife', 10 ** 9) <= 2 * lives[len(lives) // 2]
        out['role'] = kit_role(m)
        out['level'] = _get(m, 'level', None)
    except Exception as ex:
        try:
            Debug.log('V11C detect error %s: %s' % (type(ex).__name__, str(ex)[:120]))
        except Exception:
            pass
    CTX.update(out)
    try:
        Debug.log('V11C T%s type=%s ctx=%s boss=%s -> %s/%s conf=%s role=%s turret_killable=%s level=%s' % (
            _get(Fight, 'turn'), CTX['type'], CTX['context'], CTX['boss'], CTX['origin'], CTX['shape'], CTX['conf'],
            CTX['role'], CTX['turret_killable'], CTX['level']))
    except Exception:
        pass
    return CTX


def leek_profile():
    """(profile, how): our own leek by Fight.me.leekID, then by name; everyone else (Cure, godsons...) = main."""
    m = Fight.me
    lid = _get(m, 'leekID', None)
    if lid in LEEK_IDS:
        return LEEK_IDS[lid], 'id'
    nm = _get(m, 'name', None)
    if nm in LEEK_NAMES:
        return LEEK_NAMES[nm], 'name'
    return 'main', 'default'


def mode_layers(t):
    return ['mode', 'mode_%d' % t] if t in MODE_TYPES else []


def ait_layers(ctx):
    small = ctx.get('level') is not None and ctx['level'] < SMALL_LVL
    return ['ait', 'ait_' + ctx['shape']] + (['ait_small'] if small else [])


def profile_layers(ctx):
    """The layer names for this fight, lowest first."""
    fp = FORCE_PROFILE
    if fp is not None:
        fp = PROFILE_ALIAS.get(fp, fp)
        if fp == 'ait':
            return ait_layers(ctx)
        for t, n in MODE_NAMES.items():
            if fp == n:
                return mode_layers(t)
        return mode_layers(ctx['type']) + [fp]          # 'main' is a layer too (empty until 2026-11-27)
    if ctx['origin'] == 'ait':
        return ait_layers(ctx)
    p, _ = leek_profile()
    return mode_layers(ctx['type']) + [p]


def bind_dispatch():
    """What the module bound at load time from switches a profile can change, re-bound from their current values."""
    global geo, enemy_reply, over, CHK_N, CHK_E, SUMMON_CHIPS
    geo = geo_ev if REPLY_LOS else geo_plain
    Ctx.enemy_cells = Ctx.enemy_cells_v if REPLY_VACATE else Ctx.enemy_cells_p
    enemy_reply = enemy_reply_risk if RISK_W else enemy_reply_plain
    over = over_cpu if (CPU_STOP and _tm is not None) else over_ops
    CHK_N = 1 if CPU_STOP else 7
    CHK_E = 0 if CPU_STOP else 3
    SUMMON_CHIPS = SUMMON_BASE + (SUM_PRE_CHIPS if SUM_PRE else ()) + (('chilli_pepper',) if PEPPER else ())


def apply_profile():
    """Once per module load (first turn() call): context -> layers -> one merged switch dict -> globals."""
    if PROF['set']:
        return
    PROF['set'] = True
    try:
        ctx = detect_context()
        if FORCE_CONTEXT:
            ctx.update(FORCE_CONTEXT)
        names = profile_layers(ctx)
        sw = {}
        for n in names:
            sw.update(PROFILES.get(n, {}))
        g = globals()
        unknown = [k for k in sw if k not in g]
        for k, v in sw.items():
            if k not in unknown:
                g[k] = v
        PROF['layers'] = tuple(names); PROF['n'] = len(sw)
        bind_dispatch()
        if 'mode' in names:
            log('V10M mode %s: tournament switches on' % ctx['type'])
        log('V11P T%s profile %s (%d switches)%s%s' % (Fight.turn, '+'.join(names) or 'main', len(sw),
                                                        ' forced %s' % FORCE_PROFILE if FORCE_PROFILE else '',
                                                        ' UNKNOWN %s' % unknown if unknown else ''))
    except Exception as ex:
        try:
            bind_dispatch()
        except Exception:
            pass
        log('V11P profile error %s: %s' % (type(ex).__name__, str(ex)[:160]))


