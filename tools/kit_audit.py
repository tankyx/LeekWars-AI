#!/usr/bin/env python3
"""kit_audit.py: which items of an imposed kit does the AI really use?

For an AI tournament round (every leek of the template), or for any saved template file:
  1. static pass: how the V10 planner classifies each weapon / chip (attack, self, scripted by name, ignored and why);
  2. dynamic pass: local team fights, every leek on both sides running the audited AI; uses per item per leek-fight,
     and what each use produced (heal, damage on enemies / on allies, other entities that received its effects).
Items never used are listed first with the static reason; then items used with no effect (e.g. a heal multiplied by
the enemies caught in its area, cast with none in it) and items that hit allies.

  python3 tools/kit_audit.py 8                                    # round id 8, template fetched from the site
  python3 tools/kit_audit.py --template tpl.json --ai V10/ab/x.py --fights 6 --copies 1 --parallel 3
  python3 tools/kit_audit.py 8 --fights 0                         # static pass only

The dynamic pass runs locally: operation budgets are not the server's, so it says which items the AI CAN use,
not how often it affords them on the server.
"""
import argparse, json, os, random, re, sys, collections
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).parent.parent

# effect type ids, as in V10/src/10_items.py
E = {1: 'damage', 2: 'heal', 3: 'buff_str', 4: 'buff_agi', 5: 'rel_shield', 6: 'abs_shield', 7: 'buff_mp', 8: 'buff_tp',
     9: 'debuff', 10: 'teleport', 11: 'permutation', 12: 'vitality', 13: 'poison', 14: 'summon', 15: 'resurrect', 16: 'kill',
     17: 'shackle_mp', 18: 'shackle_tp', 19: 'shackle_str', 20: 'damage_return', 21: 'buff_res', 22: 'buff_wis',
     23: 'antidote', 24: 'shackle_mag', 25: 'aftereffect', 26: 'vulnerability', 27: 'abs_vulnerability', 28: 'life_damage',
     29: 'steal_abs_shield', 30: 'nova_damage', 31: 'raw_buff_mp', 32: 'raw_buff_tp', 33: 'poison_to_scientific',
     34: 'damage_to_abs_shield', 35: 'damage_to_strength', 36: 'nova_damage_to_magic', 37: 'raw_abs_shield',
     38: 'raw_buff_str', 39: 'raw_buff_mag', 40: 'raw_buff_sci', 41: 'raw_buff_agi', 42: 'raw_buff_res', 43: 'propagation',
     44: 'raw_buff_wis', 45: 'nova_vitality', 46: 'attract', 47: 'shackle_agi', 48: 'shackle_wis', 49: 'remove_shackles',
     50: 'moved_to_mp', 51: 'push', 52: 'raw_buff_power', 53: 'repel', 54: 'raw_rel_shield', 55: 'ally_killed_to_agility',
     56: 'kill_to_tp', 57: 'raw_heal', 58: 'critical_to_heal', 59: 'add_state', 60: 'total_debuff', 61: 'steal_life',
     62: 'multiply_stats', 64: 'superinfection'}
OFFENSIVE = {1, 13, 64, 30, 17, 18, 19, 24, 47, 26, 27, 9}
SELF_ONLY = {2, 3, 4, 5, 6, 7, 8, 12, 20, 21, 22, 31, 32, 37, 38, 39, 40, 41, 42, 44, 52, 54, 23, 49}
MOVE = {10, 46, 51, 14, 11, 15, 16, 53}
SIM = OFFENSIVE | SELF_ONLY | {29, 59}      # effect types the plan simulator applies (59: only the Unhealable state)
T_ENEMY, T_ALLY, T_CASTER, T_LEEK, T_SUMMON = 1, 2, 4, 8, 16


def load_data(path=None):
    if path and os.path.exists(path):
        d = json.load(open(path))
    else:
        from lw_api import LWSession
        d = LWSession('main').get('/data/get-all')
        if path:
            json.dump(d, open(path, 'w'))
    return d.get('data', d)


def item_table(data):
    """item id (as templates list it) -> dict(name, weapon, cost, cooldown, effects, action template)."""
    out = {}
    for c in data['chips'].values():
        out[('chip', c['id'])] = dict(name=c['name'], weapon=False, cost=c['cost'], cooldown=c.get('cooldown', 0),
                                      effects=c['effects'], tpl=c.get('template', c['id']), minr=c['min_range'], maxr=c['max_range'])
    wid = {w['id']: w for w in data['weapons'].values()}
    for iid, it in data['items'].items():
        if it.get('type') == 1 and str(it.get('params', '')).isdigit() and int(it['params']) in wid:
            w = wid[int(it['params'])]
            out[('weapon', int(iid))] = dict(name=w['name'], weapon=True, cost=w['cost'], cooldown=0, effects=w['effects'],
                                              tpl=w.get('template', w['id']), minr=w['min_range'], maxr=w['max_range'])
    return out


def classify(it, src):
    """How the V10 planner treats one item: (class, note)."""
    types = {e['id'] for e in it['effects']}
    flags = [e.get('targets', 31) for e in it['effects']]
    on_caster = [bool((e.get('modifiers') or 0) & 4) for e in it['effects']]
    named = bool(re.search(r"['\"]%s['\"]" % re.escape(it['name']), src)) if src else False
    unknown = sorted(t for t in types if t not in SIM and t not in MOVE)
    note = []
    if unknown:
        note.append('effects the simulator does not apply: ' + ', '.join(E.get(t, str(t)) for t in unknown))
    if types & MOVE:
        cls = 'outside the planner, named in hand-written code' if named else 'IGNORED: movement / summon effect, no script for it'
        note.insert(0, ', '.join(E.get(t, str(t)) for t in sorted(types & MOVE)))
    elif types & OFFENSIVE:
        hits = any(oc or ((f & T_ENEMY) and (f & T_LEEK)) for f, oc in zip(flags, on_caster))
        cls = 'planned: attack' if hits else ('outside the planner, named in hand-written code' if named else 'IGNORED: offensive but cannot target an enemy leek')
    elif types and types <= SELF_ONLY:
        lands = any(oc or ((f & T_CASTER) and (f & T_LEEK)) for f, oc in zip(flags, on_caster))
        if lands:
            cls = 'planned: self'
        else:
            who = 'summons only' if all(not (f & T_LEEK) for f in flags) else 'allies only'
            cls = 'outside the planner, named in hand-written code' if named else 'IGNORED: lands on %s, never on the caster' % who
            note.insert(0, 'target flags %s' % sorted(set(flags)))
    else:
        cls = 'outside the planner, named in hand-written code' if named else 'IGNORED: effect type outside the planner'
    return cls, '; '.join(note)


def scenario(tpl, ai, copies, seed):
    ents = [[], []]; eid = 0
    for side in (0, 1):
        for k, L in enumerate(tpl['leeks']):
            for c in range(copies):
                ents[side].append({
                    'id': eid, 'ai': ai, 'name': 'B%d_%s%d' % (k, 'ab'[side], c), 'type': 1, 'farmer': side + 1, 'team': side + 1,
                    'level': L.get('level', 301), 'life': L['life'], 'cores': L.get('cores', 10), 'ram': L.get('ram', 10),
                    'tp': L['tp'], 'mp': L['mp'], 'strength': L.get('strength', 0), 'magic': L.get('magic', 0),
                    'agility': L.get('agility', 0), 'wisdom': L.get('wisdom', 0), 'resistance': L.get('resistance', 0),
                    'science': L.get('science', 0), 'frequency': L.get('frequency', 100),
                    'weapons': L.get('weapons', []), 'chips': L.get('chips', [])})
                eid += 1
    return {'farmers': [{'id': 1, 'name': 'A', 'country': 'fr'}, {'id': 2, 'name': 'B', 'country': 'fr'}],
            'teams': [{'id': 1, 'name': 'A'}, {'id': 2, 'name': 'B'}], 'entities': ents, 'random_seed': seed,
            'max_turns': 64, 'max_operations_per_entity': 20000000}


def one_fight(args):
    import local_test as lt
    sc, idx = args
    r = lt.run_fight(sc, idx)
    if 'error' in r:
        return {'error': r['error'][:300]}
    return {'actions': r['actions'], 'leeks': r['leeks'], 'logs': r.get('logs'), 'winner': r.get('winner'), 'turns': r.get('total_turns')}


def count_uses(fight, by_tpl):
    """{(build index, item name): uses}, leek-fights per build and, per (build, item), what its uses produced:
    casts, casts with no effect at all, heal, damage on enemies / on allies, effects put on allies / on enemies."""
    L = {l['id']: l for l in fight['leeks']}
    build = {}
    for l in fight['leeks']:
        m = re.match(r'B(\d+)_', l.get('name') or '')
        if m and not l.get('summon'):
            build[l['id']] = int(m.group(1))
    uses = collections.Counter(); held = {}; cur = None
    Y = collections.defaultdict(collections.Counter); cast = None

    def close():
        if cast is None:
            return
        y = Y[cast['k']]; y['casts'] += 1
        for k in ('heal', 'dmg_enemy', 'dmg_ally', 'fx_ally', 'fx_enemy'):
            y[k] += cast[k]
        if not (cast['heal'] or cast['dmg_enemy'] or cast['fx'] or cast['other']):
            y['noeff'] += 1

    for a in fight['actions']:
        c = a[0]
        if c == 7:
            close(); cast = None
            cur = a[1]
        elif c == 13 and cur in build:
            held[cur] = a[1]
        elif c in (12, 16) and cur in build:
            close(); cast = None
            n = by_tpl.get(('chip', a[1])) if c == 12 else by_tpl.get(('weapon', held.get(cur)))
            if n:
                uses[(build[cur], n)] += 1
                cast = dict(k=(build[cur], n), heal=0, dmg_enemy=0, dmg_ally=0, fx_ally=0, fx_enemy=0, fx=0, other=0)
        elif cast is not None and cur in L:
            if c in (8, 10):
                if c == 10 and a[1] != cur:
                    cast['other'] += 1          # something was moved (push / attract)
                else:
                    close(); cast = None
            elif c == 101 and a[1] in L and a[1] != cur:
                cast['dmg_ally' if L[a[1]]['team'] == L[cur]['team'] else 'dmg_enemy'] += a[2]
            elif c == 103:
                cast['heal'] += a[2]
            elif c in (301, 302, 304) and len(a) > 4:
                cast['fx'] += 1
                t = a[4] if c != 304 else None
                if t in L and t != cur:
                    cast['fx_ally' if L[t]['team'] == L[cur]['team'] else 'fx_enemy'] += 1
            elif c in (9, 104, 107, 110, 11, 14, 15) or (300 < c < 320):
                cast['other'] += 1
    close()
    per_build = collections.Counter(build.values())
    return uses, per_build, Y


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('round', nargs='?', type=int, help='AI tournament round id (template fetched from the site)')
    ap.add_argument('--template', help='saved /ai-tournament/get/<id> answer, or a bare {"leeks": [...]} file')
    ap.add_argument('--ai', default='V10/ab/ait_r2a.py', help='AI file, relative to the repo (default: the tournament build)')
    ap.add_argument('--fights', type=int, default=6)
    ap.add_argument('--copies', type=int, default=1, help='leeks per build per side (1 = every build once a side)')
    ap.add_argument('--parallel', type=int, default=2)
    ap.add_argument('--data', help='cache file for /data/get-all')
    ap.add_argument('--fight-files', nargs='*', default=[], help='saved fights ({fight:{data}} or {fight}) to count as well')
    ap.add_argument('--out', help='write the report as JSON')
    a = ap.parse_args()
    if a.template:
        g = json.load(open(a.template))
    else:
        from lw_api import LWSession
        g = LWSession('main').get('/ai-tournament/get/%d' % a.round)
    t = g.get('tournament', g); tpl = t.get('template') or t
    if not tpl or not tpl.get('leeks'):
        raise SystemExit('no template published for this round yet')
    data = load_data(a.data); items = item_table(data)
    by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v['name'] for v in items.values()}
    src = open(ROOT / a.ai).read() if (ROOT / a.ai).exists() else ''
    builds = []
    for k, L in enumerate(tpl['leeks']):
        kit = []
        for wid in L.get('weapons', []):
            it = items.get(('weapon', wid))
            kit.append((it, ) + classify(it, src) if it else (dict(name='weapon %s' % wid, weapon=True, cost=0, cooldown=0), 'unknown item', ''))
        for cid in L.get('chips', []):
            it = items.get(('chip', cid))
            kit.append((it, ) + classify(it, src) if it else (dict(name='chip %s' % cid, weapon=False, cost=0, cooldown=0), 'unknown item', ''))
        builds.append(kit)
    uses = collections.Counter(); leek_fights = collections.Counter(); errs = 0; nf = 0; turns = []
    yields = collections.defaultdict(collections.Counter)
    if a.fights > 0:
        rnd = random.Random(20261124)
        jobs = [(scenario(tpl, a.ai, a.copies, rnd.randint(1, 2 ** 31 - 1)), i) for i in range(a.fights)]
        with ProcessPoolExecutor(max_workers=a.parallel) as ex:
            for r in ex.map(one_fight, jobs):
                if 'error' in r:
                    errs += 1; print('fight error:', r['error'], file=sys.stderr)
                    continue
                u, pb, yy = count_uses(r, by_tpl)
                uses.update(u); leek_fights.update(pb); nf += 1; turns.append(r.get('turns') or 0)
                for k, v in yy.items():
                    yields[k].update(v)
                errs += json.dumps(r.get('logs')).count('V10 error')
    ext = collections.Counter(); ext_lf = collections.Counter()
    for p in a.fight_files:
        d = json.load(open(p)); ft = d.get('fight', d); dd = ft.get('data', ft)
        # saved server fights: builds recognised by their stats (life, strength, tp)
        key = {(L['life'], L.get('strength', 0), L['tp']): k for k, L in enumerate(tpl['leeks'])}
        for l in dd['leeks']:
            k = key.get((l.get('life'), l.get('strength', 0), l.get('tp')))
            if k is not None and not l.get('summon'):
                l['name'] = 'B%d_x' % k
            elif not l.get('summon'):
                l['name'] = 'other'
        u, pb, _yy = count_uses(dd, by_tpl); ext.update(u); ext_lf.update(pb)
    rep = []
    print('AI %s | local team fights: %d (%d a side, mean %.0f turns), V10 errors in logs: %d%s' % (
        a.ai, nf, a.copies * len(builds), (sum(turns) / len(turns)) if turns else 0, errs,
        (' | saved fights: %d' % len(a.fight_files)) if a.fight_files else ''))
    for k, kit in enumerate(builds):
        L = tpl['leeks'][k]
        print('\nBuild %d: life %s, STR %s, MAG %s, SCI %s, AGI %s, WIS %s, RES %s, TP %s, MP %s, %s cores' % (
            k, L['life'], L.get('strength', 0), L.get('magic', 0), L.get('science', 0), L.get('agility', 0), L.get('wisdom', 0),
            L.get('resistance', 0), L['tp'], L['mp'], L.get('cores')))
        rows = []
        for it, cls, note in kit:
            n = uses[(k, it['name'])]; lf = leek_fights[k]
            e = ext[(k, it['name'])]; elf = ext_lf[k]
            rows.append((n / lf if lf else None, e / elf if elf else None, it, cls, note))
        rows.sort(key=lambda r: ((r[0] or 0) + (r[1] or 0), r[2]['name']))
        print('  %-22s %-7s %4s %3s %7s %7s | %-52s | %s' % ('item', 'kind', 'cost', 'cd', 'uses/f', 'saved/f', 'per use: heal, damage enemies / allies, others reached', 'planner'))
        for u, e, it, cls, note in rows:
            y = yields.get((k, it['name'])) or {}
            n = y.get('casts', 0)
            if n:
                eff = '%4.0f heal, %4.0f / %3.0f dmg, %.2f allies %.2f enemies' % (y['heal'] / n, y['dmg_enemy'] / n, y['dmg_ally'] / n, y['fx_ally'] / n, y['fx_enemy'] / n)
                if y['noeff'] * 2 >= n:
                    eff += ' NO EFFECT %d%%' % round(100.0 * y['noeff'] / n)
            else:
                eff = ''
            print('  %-22s %-7s %4s %3s %7s %7s | %-52s | %s%s' % (
                it['name'], 'weapon' if it['weapon'] else 'chip', it['cost'], it['cooldown'],
                '-' if u is None else ('NEVER' if u == 0 else '%.1f' % u), '-' if e is None else ('NEVER' if e == 0 else '%.1f' % e), eff,
                cls, (' [' + note + ']') if note else ''))
            rep.append(dict(build=k, item=it['name'], weapon=it['weapon'], cost=it['cost'], cooldown=it['cooldown'],
                            uses_per_fight=u, saved_uses_per_fight=e, planner=cls, note=note, casts=n,
                            no_effect_share=(y['noeff'] / n) if n else None, heal_per_use=(y['heal'] / n) if n else None,
                            dmg_enemy_per_use=(y['dmg_enemy'] / n) if n else None, dmg_ally_per_use=(y['dmg_ally'] / n) if n else None,
                            allies_reached_per_use=(y['fx_ally'] / n) if n else None, enemies_reached_per_use=(y['fx_enemy'] / n) if n else None))
    dead = [r for r in rep if (r['uses_per_fight'] == 0 or (r['uses_per_fight'] is None and r['planner'].startswith('IGNORED')))
            and not r['saved_uses_per_fight']]
    print('\nNever used: %d of %d kit slots' % (len(dead), len(rep)))
    for r in dead:
        print('  build %d  %-20s %s%s' % (r['build'], r['item'], r['planner'], (' [' + r['note'] + ']') if r['note'] else ''))
    waste = [r for r in rep if r.get('no_effect_share') is not None and r['no_effect_share'] >= 0.5 and r['casts'] >= 3]
    print('Used but with no effect in half of the uses or more: %d' % len(waste))
    for r in waste:
        print('  build %d  %-20s %.1f uses a fight, %d TP each, no effect in %d%% of them' % (r['build'], r['item'], r['uses_per_fight'] or 0, r['cost'], round(100 * r['no_effect_share'])))
    ff = [r for r in rep if (r.get('dmg_ally_per_use') or 0) >= 10]
    for r in ff:
        print('  build %d  %-20s hits allies: %.0f damage per use (enemies %.0f)' % (r['build'], r['item'], r['dmg_ally_per_use'], r['dmg_enemy_per_use'] or 0))
    if a.out:
        json.dump(rep, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
