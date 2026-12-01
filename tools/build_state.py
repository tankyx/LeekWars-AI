#!/usr/bin/env python3
"""build_state.py <account> [<account> ...] [--save <dir>]: read-only state of an account's builds.

Per farmer: habs, alteration stock, spare components. Per leek: level, talent, unspent capital, stats, weapons,
chips (used / slots), the 8 component slots (native stats, alteration deltas, required level) and empty slots.
Accounts are the names of tools/config.json (main, cure, brocanteur2, brocanteur3)."""
import os, sys, json, time, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lw_api import LWSession
CACHE = os.path.join(ROOT, 'data', 'lw_data_all.json')


def data(lw):
    if not os.path.exists(CACHE) or time.time() - os.path.getmtime(CACHE) > 86400:
        json.dump(lw.get('/data/get-all'), open(CACHE, 'w'))
    return json.load(open(CACHE))['data']


def main():
    accs = [a for a in sys.argv[1:] if not a.startswith('--')]
    save = sys.argv[sys.argv.index('--save') + 1] if '--save' in sys.argv else None
    if save: accs = [a for a in accs if a != save]
    for acc in accs:
        lw = LWSession(acc); D = data(lw)
        items = {int(k): v for k, v in D['items'].items()}; nm = lambda t: items.get(t, {}).get('name', str(t))
        comps = {v['template']: v for v in D['components'].values()}
        f = lw.get('/farmer/get-from-token'); f = f.get('farmer', f)
        print('=' * 110)
        print('%s (farmer %s %s): habs %s, crystals %s, talent %s' % (acc, f.get('id'), f.get('name'), f.get('habs'), f.get('crystals'), f.get('talent')))
        spare = collections.Counter()
        for x in f.get('components') or []:
            spare[nm(x['template']) + ('*' if x.get('stats') else '')] += x.get('quantity') or 1
        print('  spare components: %s' % (', '.join('%s x%d' % kv for kv in sorted(spare.items())) or '-'))
        al = f.get('alterations') or []
        if isinstance(al, dict): al = [{'template': int(k), 'quantity': v} for k, v in al.items()]
        print('  alterations: %s' % (', '.join('%s x%s' % (nm(x.get('template')) if x.get('template') in items else x.get('template'), x.get('quantity')) for x in al) or '-'))
        res = sorted(((x.get('quantity') or 1), nm(x['template'])) for x in f.get('resources') or [])
        print('  resources (%d kinds): %s' % (len(res), ', '.join('%s %d' % (n, q) for q, n in sorted(res, reverse=True)[:40])))
        pot = collections.Counter()
        for x in f.get('potions') or []: pot[nm(x['template'])] += x.get('quantity') or 1
        print('  potions: %s | schemes owned %d | chips in stock %d kinds, weapons %d kinds' % (dict(pot), len(f.get('schemes') or []), len(f.get('chips') or []), len(f.get('weapons') or [])))
        out = {'farmer': f, 'leeks': []}
        for lid in (lw.farmer.get('leeks') or {}):
            l = lw.leek(int(lid)); out['leeks'].append(l)
            print('  ' + '-' * 104)
            print('  %s (%s) level %s talent %s | capital free %s | life %s STR %s MAG %s WIS %s AGI %s RES %s SCI %s FREQ %s | TP %s MP %s | cores %s RAM %s' % (
                l['name'], l['id'], l['level'], l.get('talent'), l.get('capital'), l.get('life'), l.get('strength'), l.get('magic'), l.get('wisdom'), l.get('agility'),
                l.get('resistance'), l.get('science'), l.get('frequency'), l.get('tp'), l.get('mp'), l.get('cores'), l.get('ram')))
            ws = [nm(w['template']) for w in l.get('weapons') or []]; cs = [nm(c['template']) for c in l.get('chips') or []]
            print('    weapons %d/%s: %s' % (len(ws), l.get('max_weapons'), ', '.join(n.replace('weapon_', '') for n in ws)))
            print('    chips %d/%s: %s' % (len(cs), l.get('max_chips'), ', '.join(n.replace('chip_', '') for n in cs)))
            for i, c in enumerate(l.get('components') or []):
                if not c:
                    print('    slot %d: EMPTY' % i); continue
                t = c['template']; base = comps.get(t, {}).get('stats', {}); st = c.get('stats') or {}
                print('    slot %d: %-18s lvl %-3s native %s%s' % (i, nm(t), items.get(t, {}).get('level'), json.dumps(base, separators=(',', ':')),
                      ('  altered ' + json.dumps(st, separators=(',', ':'))) if st else ''))
            print('    ai: %s' % json.dumps(l.get('ai'))[:120])
        if save:
            os.makedirs(save, exist_ok=True); json.dump(out, open(os.path.join(save, acc + '.json'), 'w'))


if __name__ == '__main__':
    main()
