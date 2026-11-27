#!/usr/bin/env python3
"""Per-boss builds in the account loadouts that V11's beforeFight() switch loads (V11/src/89_loadout.py,
Fight.me.setLoadout(name, True)): '<AL|ED|KG|MH> Boss' (Fennel) and '<..> Pumpkin' on main, '<LR|DF|DH|PS> Pumpkin'
on Cure. Data only: no loadout is applied to a leek here (the owner retired every external kit switch).

    python3 tools/boss_loadouts_v11.py --dry      # print the plan, write nothing
    python3 tools/boss_loadouts_v11.py            # PUT /loadout/update, then read back and verify

Every loadout keeps the leek's CURRENT components (same index, same template: the equipped instance and its
alterations are kept; the old 'XX Boss' loadouts carried stale parts and cost Kirby 460 life / 1 MP / 80 RES,
GTGabi and Zoulman 2 TP). Stats are capital maps that sum to the leek's whole budget (1780): a loadout whose
capital differs from the previous fight's costs one restat potion when V11 loads it.

Builds (2026-11-27, chosen with tools/local_pumpkin.py on a clone of live fight 54993820, see the report):
  PUMPKIN  base RES 300 on every leek (Zoulman keeps 378), the three mages (Payou, DawnFall, DuskHope) on STR with
           STR weapons, Kirby / GTGabi on their Fennel lines; chip kits unchanged (see PUMPKIN below)
  FENNEL   AL / ED / KG: tools/boss_build.py PLANS (strikers with own RES 275-320 and TP 20, Kurt RES 560 tank),
           the respec that took the 4-leek Fennel from 5/20 (chip-only) to ~55% in October; MH keeps the ladder
           stats (buffs do not scale with SCI on live). Kits: tools/boss_swap.py KITS cut to the chip slots.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lw_api import LWSession
import boss_swap as bs, boss_build as bb

ACCOUNTS = {'main': {'AL': 20443, 'ED': 129288, 'KG': 129295, 'MH': 129296},
            'cure': {'LR': 19703, 'DF': 21175, 'DH': 129801, 'PS': 130236}}
BUDGET = 1780
MAG_WEAPONS = ['double_gun', 'flame_thrower', 'gazor', 'plutonium_bazooka']   # Payou's ladder MAG set (MH Ladder)

# ---- Pumpkin: capital maps ('ladder' = the leek's current capital), weapons (None = keep the loadout's) ----
# Local sim (tools/local_pumpkin.py, template = live fight 54993820, V11, 40 paired seeds 101-140): ladder stats 23/40
# wins (live today 7/20); base RES 300 on everyone paid with the damage stat 35/40 (dead by round 12 3.65 -> 1.55,
# p<0.001); + the three mages respecced MAG -> STR on STR weapons (the Nov 3-4 'PkRes' shape, 82-86% live) 38/40,
# dealt +9.7k (p=0.002); Kirby / GTGabi on their Fennel PLANS lines instead (no potion after a Fennel batch) 39/40.
# Payou's MAG weapons on the MAG ladder stats: no gain (22/40).
PUMPKIN = {
    'AL': bb.capital(bb.PLANS['AdaLovelace']['base']),      # = 'AL Boss': STR 510 RES 320 TP 20 MP 6
    'ED': bb.capital(bb.PLANS['EdsgerDijkstra']['base']),   # = 'ED Boss': STR 500 RES 275 TP 20 MP 7
    'KG': 'ladder',                                         # already RES 378
    'MH': {'strength': 386, 'wisdom': 200, 'agility': 170, 'resistance': 200, 'life': 254, 'tp': 450, 'mp': 120},  # MAG -> STR 443, RES 300
    'LR': {'strength': 380, 'wisdom': 86, 'science': 241, 'resistance': 200, 'life': 288, 'tp': 525, 'mp': 60},    # STR 440, RES 300
    'DF': {'strength': 360, 'wisdom': 105, 'agility': 29, 'resistance': 200, 'life': 361, 'tp': 605, 'mp': 120},   # MAG -> STR 430, RES 300
    'DH': {'strength': 420, 'wisdom': 160, 'agility': 43, 'resistance': 200, 'life': 207, 'tp': 690, 'mp': 60},    # MAG -> STR 460, RES 300
    'PS': {'strength': 528, 'wisdom': 171, 'resistance': 200, 'life': 371, 'tp': 450, 'mp': 60},                   # RES 250 -> 300
}
PUMPKIN_WEAPONS = {'MH': ['destroyer', 'grenade_launcher', 'laser', 'b_laser'],           # tools/pk_respec.py WEAPONS
                   'DF': ['destroyer', 'unstable_destroyer', 'grenade_launcher', 'laser'],
                   'DH': ['destroyer', 'illicit_grenade_launcher', 'grenade_launcher', 'b_laser']}

# ---- Fennel (main only) ----
FENNEL = {'AL': bb.capital(bb.PLANS['AdaLovelace']['base']), 'ED': bb.capital(bb.PLANS['EdsgerDijkstra']['base']),
          'KG': bb.capital(bb.PLANS['KurtGodel']['base']), 'MH': 'ladder'}


def names(lw):
    I = lw.get('/item/get-all'); I = I.get('items', I)
    nm = {int(k): v['name'] for k, v in I.items()}
    return nm, {v: k for k, v in nm.items()}


def short(nm, t):
    n = nm.get(t, str(t))
    return n.split('_', 1)[1] if n.startswith(('chip_', 'weapon_')) else n


def plan_for(acct, tag, kind, l, lo, nm, rev):
    """(stats, chips, weapons, comps) for one loadout."""
    comps = [{'index': i, 'template': c['template']} for i, c in enumerate(l.get('components') or []) if c]
    if kind == 'Boss':
        stats = FENNEL[tag]
        chips = [rev['chip_' + c] for c in bs.KITS[tag][:l['max_chips']]]
        weapons = lo['weapons'] + (lo.get('forgotten_weapons') or [])
    else:
        stats = PUMPKIN.get(tag, 'ladder')
        chips = list(lo['chips'])      # the Pumpkin chip kits played today (boss_swap.PK_KITS / cure_kit.KITS cut to the slots)
        w = PUMPKIN_WEAPONS.get(tag)
        weapons = [rev['weapon_' + x] for x in w] if w else lo['weapons'] + (lo.get('forgotten_weapons') or [])
    if stats == 'ladder':
        stats = bs.capital_map(l)
    return dict(stats), chips, weapons, comps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--only', default='Boss,Pumpkin', help='loadout kinds to write')
    a = ap.parse_args()
    kinds = a.only.split(',')
    bad = 0
    for acct, leeks in ACCOUNTS.items():
        lw = LWSession(acct)
        nm, rev = names(lw)
        los = bs.loadouts(lw)
        want = {}
        for tag, lid in leeks.items():
            l = bs.leek(lw, lid)
            for kind in kinds:
                name = '%s %s' % (tag, kind)
                if name not in los:
                    continue
                stats, chips, weapons, comps = plan_for(acct, tag, kind, l, los[name], nm, rev)
                tot = sum(stats.values())
                if tot != BUDGET:
                    print('  %s: capital %d != %d - SKIPPED' % (name, tot, BUDGET)); bad += 1; continue
                want[name] = (stats, chips, weapons, comps)
                print('%-11s %s\n     chips(%d) %s\n     weapons %s' % (name, stats, len(chips), [short(nm, t) for t in chips],
                                                                   [short(nm, t) for t in weapons]))
                if not a.dry:
                    bs.update(lw, los[name], weapons, chips, comps, stats)
        if a.dry:
            continue
        los = bs.loadouts(lw)
        for name, (stats, chips, weapons, comps) in want.items():
            lo = los[name]
            got_w = sorted(lo['weapons'] + (lo.get('forgotten_weapons') or []))
            got_c = sorted(c['template'] for c in lo.get('components') or [])
            diffs = []
            if lo['stats'] != stats or sum(lo['stats'].values()) != BUDGET:
                diffs.append('stats %s' % lo['stats'])
            if sorted(lo['chips']) != sorted(chips):
                diffs.append('chips missing %s' % [short(nm, t) for t in chips if t not in lo['chips']])
            if got_w != sorted(weapons):
                diffs.append('weapons %s' % [short(nm, t) for t in got_w])
            if got_c != sorted(c['template'] for c in comps):
                diffs.append('components %s' % [short(nm, t) for t in got_c])
            bad += bool(diffs)
            print('  read back %-11s %s (capital %d, forgotten %s)' % (name, 'OK' if not diffs else 'DIFF ' + '; '.join(diffs),
                  sum(lo['stats'].values()), [short(nm, t) for t in lo.get('forgotten_weapons') or []]))
    if bad:
        sys.exit(2)


if __name__ == '__main__':
    main()
