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
  python3 tools/kit_audit.py --leek all --data data/ait/data_all.json   # ladder mode: the four main leeks' real solo fights

The dynamic pass runs locally: operation budgets are not the server's, so it says which items the AI CAN use,
not how often it affords them on the server.

Ladder mode (--leek): the real solo ladder fights of our leeks with their current kit, fights where the server cut the
AI left out. Yardstick per item: the opponents of those fights that hold the same item (they face OUR leeks, so
antidote / liberation rates are not comparable). Also per leek: TP left on turns with and without an offensive item,
chips that were ready and affordable but not cast, and what opponents cast on such turns. Poison ticks are not
attributed to the cast, so "damage per use" reads 0 for poisons.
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


def count_uses(fight, by_tpl, build=None):
    """{(build index, item name): uses}, leek-fights per build and, per (build, item), what its uses produced:
    casts, casts with no effect at all, heal, damage on enemies / on allies / on the caster, effects put on allies /
    on enemies. `build`: leek id -> group key (default: the build index in the local test names B<k>_...)."""
    L = {l['id']: l for l in fight['leeks']}
    if build is None:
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
        for k in ('heal', 'dmg_enemy', 'dmg_ally', 'dmg_self', 'fx_ally', 'fx_enemy'):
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
                cast = dict(k=(build[cur], n), heal=0, dmg_enemy=0, dmg_ally=0, dmg_self=0, fx_ally=0, fx_enemy=0, fx=0, other=0)
        elif cast is not None and cur in L:
            if c in (8, 10):
                if c == 10 and a[1] != cur:
                    cast['other'] += 1          # something was moved (push / attract)
                else:
                    close(); cast = None
            elif c == 101 and a[1] in L and a[1] != cur:
                cast['dmg_ally' if L[a[1]]['team'] == L[cur]['team'] else 'dmg_enemy'] += a[2]
            elif c == 101 and a[1] == cur:
                cast['dmg_self'] += a[2]        # caught in its own area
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


MAIN = {'Kirby54': 20443, 'GTGabi': 129288, 'Zoulman': 129295, 'Payou': 129296}
AI_LOCAL = {'v10.py': 'V10/ab/modes_main_t.py', 'v10_gtgabi.py': 'V10/ab/modes_gt_t.py', 'v10_payou.py': 'V10/ab/modes_payou_t.py'}


def cached_fight(lw, fid):
    p = ROOT / 'data' / 'fight_cache' / ('%d.json' % fid)
    if p.exists():
        try:
            f = json.load(open(p))
            if isinstance(f.get('data'), dict) and f['data'].get('actions'):
                return f
        except Exception:
            pass
    d = lw.get('/fight/get/%d' % fid); f = d.get('fight', d) if isinstance(d, dict) else {}
    if isinstance(f.get('data'), dict) and f['data'].get('actions'):
        json.dump(f, open(p, 'w'))
        return f
    return None


def turn_profile(dd, lid, by_item, kit=(), init=None):
    """One leek's turns from the fight's first damage on, the last turn left out: dicts with off (an offensive item was
    used), left (TP not spent, out of the real TP of that turn: the end-of-turn action carries the leek's TP with its
    buffs and shackles), used (item names), ready (kit chips with a cooldown that were ready at the start of the turn,
    from the uses seen so far and the initial cooldowns)."""
    L = {l['id']: l for l in dd['leeks']}
    turn = 0; cur = None; held = None; first = None; T = None; mine = 0; lastuse = {}; out = []
    last = max([x[1] for x in dd['actions'] if x[0] == 6] or [0])
    for x in dd['actions']:
        c = x[0]
        if c == 6:
            turn = x[1]
        elif c == 7:
            cur = x[1]; T = None
            if cur == lid:
                mine += 1
                T = dict(turn=turn, sp=0, tp=L[lid].get('tp', 0), off=False, used=[], ready=[
                    it for it in kit if it['cooldown'] != 0 and (
                        (it['name'] not in lastuse and (init or {}).get(it['name'], 0) < mine) or
                        (it['name'] in lastuse and it['cooldown'] > 0 and lastuse[it['name']] + it['cooldown'] <= mine))])
                out.append(T)
        elif T is not None:
            if c == 13:
                held = x[1]; T['sp'] += 1
            elif c == 8 and x[1] == lid and len(x) > 2:
                T['tp'] = x[2]
            elif c in (12, 16):
                it = by_item.get(('chip', x[1])) if c == 12 else by_item.get(('weapon', held))
                if it:
                    T['sp'] += it['cost']; T['used'].append(it['name']); lastuse[it['name']] = mine
                    if it['weapon'] or ({e['id'] for e in it['effects']} & OFFENSIVE):
                        T['off'] = True
        if c == 101 and first is None:
            first = turn
    if first is None:
        return []
    for T in out:
        T['left'] = max(0, T['tp'] - T['sp'])
    return [T for T in out if first <= T['turn'] < last]


def ladder_audit(a):
    """Real solo ladder fights instead of local ones: one report per leek named in --leek."""
    import time, calendar
    from lw_api import LWSession
    lw = LWSession('main')
    data = load_data(a.data); items = item_table(data)
    by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v['name'] for v in items.values()}
    by_item = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v for v in items.values()}
    chip_init = {c['id']: (c.get('initial_cooldown') or 0) for c in data['chips'].values()}
    since = calendar.timegm(time.strptime(a.since, '%Y-%m-%d'))
    until = calendar.timegm(time.strptime(a.until, '%Y-%m-%d')) + 86400 if a.until else 1e12
    fp = ROOT / 'data' / 'ladder' / 'kit_audit_logflags.json'
    flags = json.load(open(fp)) if fp.exists() else {}
    names = list(MAIN) if a.leek == ['all'] else a.leek
    per_leek = {}; pool_uses = collections.Counter(); pool_fights = collections.Counter(); pool_y = collections.defaultdict(collections.Counter)
    for name in names:
        lid = MAIN.get(name) or int(name)
        L = lw.leek(lid); name = L['name']
        ai_name = (L.get('ai') or {}).get('name', '?')
        ai = a.ai_ladder or AI_LOCAL.get(ai_name, '')
        src = open(ROOT / ai).read() if ai and (ROOT / ai).exists() else ''
        kit_w = [w['template'] for w in L['weapons']]; kit_c = [c['template'] for c in L['chips']]
        kit = [items[('weapon', w)] for w in kit_w if ('weapon', w) in items] + [items[('chip', c)] for c in kit_c if ('chip', c) in items]
        chips = [it for it in kit if not it['weapon']]; init = {items[('chip', c)]['name']: chip_init.get(c, 0) for c in kit_c if ('chip', c) in items}
        hist = (lw.get('/history/get-leek-history/%d' % lid) or {}).get('fights', [])
        solo = [f for f in hist if f.get('context') == 2 and f.get('type') == 0 and since <= f['date'] < until and f.get('status') == 2]
        solo = solo[:a.max_fights] if a.max_fights else solo
        st = collections.Counter(); uses = collections.Counter(); Y = collections.defaultdict(collections.Counter)
        res = collections.Counter(); turns = []; tp_us = []; tp_op = []; kept = []
        for h in solo:
            fid = h['id']
            f = cached_fight(lw, fid)
            if not f:
                st['no data'] += 1; continue
            dd = f['data']
            me = [l for l in dd['leeks'] if l.get('name') == name and not l.get('summon')]
            if len(me) != 1:
                st['leek not found'] += 1; continue
            me = me[0]
            eq = me.get('equipment') or {}
            if eq and (set(eq.get('weapons', [])) != set(kit_w) or set(eq.get('chips', [])) != set(kit_c)):
                st['other kit'] += 1; continue
            fl = flags.get(str(fid))
            if fl is None:
                s = json.dumps(lw.get('/fight/get-logs/%d' % fid))
                fl = flags[str(fid)] = dict(cut='too_much_ops' in s, err=s.count('V10 error'), v10='V10K' in s or 'V10 ' in s)
            if fl['cut']:
                st['AI cut by the server'] += 1; continue
            if not fl['v10']:
                st['no V10 log'] += 1; continue
            st['errors'] += fl['err']
            real = {l['id']: l['id'] for l in dd['leeks'] if not l.get('summon')}
            u, _pb, yy = count_uses(dd, by_tpl, real)
            w = f.get('winner', 0); mine = me['team']
            res['W' if w == mine else ('D' if w == 0 else 'L')] += 1
            kept.append(fid); turns.append(max([x[1] for x in dd['actions'] if x[0] == 6] or [0]))
            for l in dd['leeks']:
                if l.get('summon'):
                    continue
                if l['id'] == me['id']:
                    for (k, n), v in u.items():
                        if k == l['id']:
                            uses[n] += v
                    for (k, n), v in yy.items():
                        if k == l['id']:
                            Y[n].update(v)
                    tp_us += turn_profile(dd, l['id'], by_item, chips, init)
                else:      # the opponent: one more holder of whatever it carries
                    e2 = l.get('equipment') or {}
                    held = [items[('weapon', x)]['name'] for x in e2.get('weapons', []) if ('weapon', x) in items] + \
                           [items[('chip', x)]['name'] for x in e2.get('chips', []) if ('chip', x) in items]
                    for n in held:
                        pool_fights[n] += 1; pool_uses[n] += u.get((l['id'], n), 0)
                        if (l['id'], n) in yy:
                            pool_y[n].update(yy[(l['id'], n)])
                    tp_op += turn_profile(dd, l['id'], by_item)
        per_leek[name] = dict(L=L, ai=ai, ai_name=ai_name, src=src, kit=kit, st=st, uses=uses, Y=Y, res=res, turns=turns, tp_us=tp_us,
                              tp_op=tp_op, n=len(kept), solo=len(solo))
        json.dump(flags, open(fp, 'w'))
    rep = []
    for name, P in per_leek.items():
        L = P['L']; n = P['n']; st = P['st']
        print('\n%s: talent %s | AI %s (%s) | solo ladder fights %s..%s: %d, kept %d (%s) | %d W / %d L / %d D, mean %.1f turns, V10 errors %d' % (
            name, L.get('talent'), P['ai_name'], P['ai'] or 'no local copy', a.since, a.until or 'now', P['solo'], n,
            ', '.join('%s %d' % (k, v) for k, v in st.items() if k != 'errors' and v) or 'none left out',
            P['res']['W'], P['res']['L'], P['res']['D'], (sum(P['turns']) / len(P['turns'])) if P['turns'] else 0, st['errors']))
        print('  life %s, STR %s, MAG %s, SCI %s, AGI %s, WIS %s, RES %s, TP %s, MP %s, %s cores' % (
            L.get('total_life'), L.get('total_strength'), L.get('total_magic'), L.get('total_science'), L.get('total_agility'),
            L.get('total_wisdom'), L.get('total_resistance'), L.get('total_tp'), L.get('total_mp'), L.get('total_cores')))
        prof = {}
        for who, tt in (('us', P['tp_us']), ('op', P['tp_op'])):
            non = [t for t in tt if not t['off']]; off = [t for t in tt if t['off']]
            cast = collections.Counter(u for t in non for u in t['used'])
            prof[who] = dict(turns=len(tt), share_non=len(non) / max(1, len(tt)), left_non=sum(t['left'] for t in non) / max(1, len(non)),
                             left_off=sum(t['left'] for t in off) / max(1, len(off)),
                             cast_non=[(u, v / max(1, len(non))) for u, v in cast.most_common(10)])
            miss = {}
            for k, sub in (('non', non), ('off', off)):
                m = collections.Counter(it['name'] for t in sub for it in t['ready'] if it['name'] not in t['used'] and it['cost'] <= t['left'])
                miss[k] = [(u, v / max(1, len(sub))) for u, v in m.most_common() if v * 10 >= len(sub)]
            prof[who]['miss'] = miss
        P['prof'] = prof
        if P['tp_us']:
            u, o = prof['us'], prof['op']
            print('  turns with no offensive item, from the first damage on (last turn left out): %d%%, %.1f TP left | its opponents: %d%%, %.1f left' % (
                100 * u['share_non'], u['left_non'], 100 * o['share_non'], o['left_non']))
            print('  turns with one: %.1f TP left | its opponents: %.1f' % (u['left_off'], o['left_off']))
            for k, lab in (('non', 'no offensive item'), ('off', 'an offensive item')):
                if u['miss'][k]:
                    print('  chips ready and affordable with the TP left but not cast, share of the turns with %s: %s' % (
                        lab, ', '.join('%s %d%%' % (x, 100 * v) for x, v in u['miss'][k])))
            print('  cast per turn with no offensive item: ' + ', '.join('%s %.2f' % x for x in u['cast_non']))
            print('  its opponents on theirs:              ' + ', '.join('%s %.2f' % x for x in o['cast_non']))
        if not n:
            continue
        rows = []
        for it in P['kit']:
            cls, note = classify(it, P['src'])
            rows.append((P['uses'][it['name']] / n, it, cls, note))
        rows.sort(key=lambda r: (r[0], r[1]['name']))
        print('  %-22s %-6s %4s %3s %6s | %-46s | %-24s | %s' % ('item', 'kind', 'cost', 'cd', 'uses/f', 'per use: heal, damage enemy / self, no effect', 'opponents holding it', 'planner'))
        for u, it, cls, note in rows:
            y = P['Y'].get(it['name']) or {}; c = y.get('casts', 0); nm = it['name']
            eff = ('%4.0f heal, %4.0f / %3.0f dmg, none %2d%%' % (y['heal'] / c, y['dmg_enemy'] / c, y['dmg_self'] / c, round(100.0 * y['noeff'] / c))) if c else ''
            pf = pool_fights[nm]; py = pool_y.get(nm) or {}; pc = py.get('casts', 0)
            peer = ('%3d fights, %4.1f /f%s' % (pf, pool_uses[nm] / pf, (', none %d%%' % round(100.0 * py['noeff'] / pc)) if pc else '')) if pf else ''
            print('  %-22s %-6s %4s %3s %6s | %-46s | %-24s | %s%s' % (nm, 'weapon' if it['weapon'] else 'chip', it['cost'], it['cooldown'],
                  'NEVER' if u == 0 else '%.2f' % u, eff, peer, cls, (' [' + note + ']') if note else ''))
            rep.append(dict(leek=name, item=nm, weapon=it['weapon'], cost=it['cost'], cooldown=it['cooldown'], fights=n, uses_per_fight=u,
                            casts=c, no_effect_share=(y['noeff'] / c) if c else None, heal_per_use=(y['heal'] / c) if c else None,
                            dmg_enemy_per_use=(y['dmg_enemy'] / c) if c else None, dmg_self_per_use=(y['dmg_self'] / c) if c else None,
                            holders_fights=pf, holders_uses_per_fight=(pool_uses[nm] / pf) if pf else None,
                            holders_no_effect_share=(py['noeff'] / pc) if pc else None, planner=cls, note=note))
        rep.append(dict(leek=name, profile=P['prof']))
    prof_rows = [r for r in rep if 'profile' in r]; rep = [r for r in rep if 'profile' not in r]
    print('\nNever used:')
    for r in rep:
        if r['uses_per_fight'] == 0:
            print('  %-8s %-20s %s%s%s' % (r['leek'], r['item'], r['planner'], (' [' + r['note'] + ']') if r['note'] else '',
                  (' | opponents holding it: %.1f uses a fight over %d fights' % (r['holders_uses_per_fight'], r['holders_fights'])) if r['holders_fights'] else ''))
    print('Used at under half the rate of the opponents holding the same item (10+ of their fights):')
    for r in rep:
        if r['uses_per_fight'] and r['holders_fights'] >= 10 and r['uses_per_fight'] < 0.5 * r['holders_uses_per_fight']:
            print('  %-8s %-20s %.2f a fight, opponents %.2f (%d fights), %d TP' % (r['leek'], r['item'], r['uses_per_fight'], r['holders_uses_per_fight'], r['holders_fights'], r['cost']))
    print('No effect in a third of the uses or more (5+ uses):')
    for r in rep:
        if r['casts'] >= 5 and r['no_effect_share'] >= 1 / 3:
            print('  %-8s %-20s %.2f uses a fight, %d TP each, no effect in %d%%%s' % (r['leek'], r['item'], r['uses_per_fight'], r['cost'], round(100 * r['no_effect_share']),
                  (' (opponents: %d%%)' % round(100 * r['holders_no_effect_share'])) if r['holders_no_effect_share'] is not None else ''))
    print('Caught in its own area (10+ damage per use):')
    for r in rep:
        if (r['dmg_self_per_use'] or 0) >= 10:
            print('  %-8s %-20s %.0f on itself per use, %.0f on the enemy' % (r['leek'], r['item'], r['dmg_self_per_use'], r['dmg_enemy_per_use'] or 0))
    if a.out:
        json.dump(dict(items=rep, turn_profiles=prof_rows), open(a.out, 'w'), indent=1)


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
    ap.add_argument('--leek', nargs='*', help='ladder mode: our leeks by name (Kirby54 GTGabi Zoulman Payou, or all); real solo ladder fights, opponents holding the same item as a yardstick')
    ap.add_argument('--since', default='2026-11-19', help='ladder mode: first UTC day (default 2026-11-19: last kit / AI change was 11-18)')
    ap.add_argument('--until', help='ladder mode: last UTC day')
    ap.add_argument('--max-fights', type=int, default=0, help='ladder mode: most recent fights only')
    ap.add_argument('--ai-ladder', help='ladder mode: local copy of the AI file (default: by the live AI name)')
    a = ap.parse_args()
    if a.leek:
        return ladder_audit(a)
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
