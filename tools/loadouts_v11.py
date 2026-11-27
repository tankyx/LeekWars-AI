"""loadouts_v11.py [--dry]: the account loadouts V11's beforeFight() switch applies (V11/src/89_loadout.py).

main: '<AL|ED|KG|MH> Boss' (Fennel) and '<..> Pumpkin' are made by tools/boss_swap.py prepare [--set pumpkin]
(chip kits on the current weapons / components / ladder stats). Cure: '<LR|DF|DH|PS> Pumpkin' made here from
tools/cure_kit.py KITS['pumpkin'] cut to the leek's chip slots, with its current weapons, components and
ladder capital (so setLoadout(name, True) costs no potion; a respec build in a loadout's stats would spend one)."""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lw_api import LWSession
import boss_swap as bs, cure_kit as ck
TAG = {'LeekRain': 'LR', 'DawnFall': 'DF', 'DuskHope': 'DH', 'ProdigalSon': 'PS'}
dry = '--dry' in sys.argv
lw = LWSession('cure'); nm = ck.names(lw); rev = {v: k for k, v in nm.items()}
los = bs.loadouts(lw)
for n, lid in ck.LEEKS.items():
    l = bs.leek(lw, lid)
    chips = [rev[c] for c in ck.KITS['pumpkin'][n][:l['max_chips']]]
    weapons = sorted(w['template'] for w in l['weapons'])
    comps = [{'index': i, 'template': c['template']} for i, c in enumerate(l.get('components') or []) if c]
    stats = bs.capital_map(l)
    name = '%s Pumpkin' % TAG[n]
    print('%s: chips %s | weapons %d | components %d | stats %s' % (name, [nm[c] for c in chips], len(weapons), len(comps), stats))
    if dry:
        continue
    if name in los:
        bs.update(lw, los[name], weapons, chips, comps, stats)
    else:
        r = bs.call(lw, 'POST', '/loadout/create', name=name, icon='', weapons=json.dumps(weapons), chips=json.dumps(chips),
                    components=json.dumps(comps), stats=json.dumps(stats))
        print('  created: %s' % str(r)[:160])
