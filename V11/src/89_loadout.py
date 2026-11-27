# ---- 89_loadout: the leek's own loadout per fight (beforeFight hook) -------------------------------------------------
# Owner 2026-11-27: "load the boss loadout, run the boss fights, then go back to solo loadout. Use the potions" - the AI
# switches, no external kit swap. beforeFight() runs once before turn 1 (combat actions denied; other entities' stats
# masked, their names visible). Fight.me.setLoadout(name, True) applies a saved account loadout for THIS fight only,
# stats included: a restat potion is charged only when its capital differs from the previous fight's. A fight without
# the call plays the leek's persistent (ladder) setup, so going back to Solo costs nothing and needs no call.
# Loadouts: tools/boss_swap.py prepare [--set pumpkin] (main), tools/loadouts_v11.py (Cure). What a loadout holds
# (chips, weapons, a respec build in its stats) is data on the account: change the loadout, not this code.
LOADOUT_SW = True
LOADOUT_STATS = True     # setLoadout(name, changeStats): apply the loadout's capital too (a potion when it differs)
FORCE_LOADOUT = None     # server probes only: a loadout name applied whatever the fight
LOADOUTS = {             # leek id -> {boss kind: loadout name}; Cure's leeks fight Fennel on their ladder kits
    20443: {'fennel': 'AL Boss', 'pumpkin': 'AL Pumpkin'},      # Kirby54
    129288: {'fennel': 'ED Boss', 'pumpkin': 'ED Pumpkin'},     # GTGabi
    129295: {'fennel': 'KG Boss', 'pumpkin': 'KG Pumpkin'},     # Zoulman
    129296: {'fennel': 'MH Boss', 'pumpkin': 'MH Pumpkin'},     # Payou
    19703: {'pumpkin': 'LR Pumpkin'}, 21175: {'pumpkin': 'DF Pumpkin'},       # LeekRain, DawnFall
    129801: {'pumpkin': 'DH Pumpkin'}, 130236: {'pumpkin': 'PS Pumpkin'},     # DuskHope, ProdigalSon
}
LOADOUT_LEEK_NAMES = {'Kirby54': 20443, 'GTGabi': 129288, 'Zoulman': 129295, 'Payou': 129296,
                      'LeekRain': 19703, 'DawnFall': 21175, 'DuskHope': 129801, 'ProdigalSon': 130236}
LOAD = {'kind': None, 'name': None, 'ret': None, 'err': None}


def pre_boss_kind():
    """'fennel' | 'pumpkin' | None before the fight, from the enemy mobs' names (leeks never count, see boss_on)."""
    try:
        t = _get(Fight, 'type', None)
        if t is not None and t != T_BOSS:
            return None
        names = {ename(e) for e in Fight.getEnemies() if _cls(e) not in ('Leek', 'Me')}
        if 'evil_pumpkin' in names:
            return 'pumpkin'
        if 'graal' in names or any(n in AXIS for n in names) or any(n.startswith('fennel_') for n in names):
            return 'fennel'
    except Exception:
        pass
    return None


def beforeFight():
    """Engine hook, once before turn 1: the boss loadout of this leek when the fight is a boss fight."""
    if not LOADOUT_SW:
        return
    try:
        m = Fight.me
        kind = pre_boss_kind()
        lid = _get(m, 'leekID', None)
        table = LOADOUTS.get(lid) or LOADOUTS.get(LOADOUT_LEEK_NAMES.get(_get(m, 'name', '') or '', 0)) or {}
        name = FORCE_LOADOUT or (table.get(kind) if kind else None)
        LOAD.update(kind=kind, name=name)
        if name:
            LOAD['ret'] = m.setLoadout(name, LOADOUT_STATS)
    except Exception as ex:
        LOAD['err'] = type(ex).__name__ + ': ' + str(ex)[:160] + err_where(ex)


def loadout_log():
    """Turn 1: what beforeFight() did, and the kit the leek actually carries (one 'V11L' line)."""
    try:
        m = me()
        chips = sorted(c.name for c in (m.chips or []) if c is not None)
        log('V11L T1 boss=%s loadout=%s -> %s%s | %d chips %s | tp %s mp %s life %s' % (
            LOAD['kind'], LOAD['name'], LOAD['ret'], (' ERROR ' + LOAD['err']) if LOAD['err'] else '',
            len(chips), ' '.join(chips[:30]), m.tp, m.mp, m.life))
    except Exception as ex:
        log('V11L log error ' + type(ex).__name__ + ': ' + str(ex)[:120])
