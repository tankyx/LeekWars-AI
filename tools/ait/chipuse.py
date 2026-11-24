"""chipuse.py <tag>: per chip, who receives its effects, candidate side vs live side, in a chain's server fights."""
import sys, re, json, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import kit_audit as ka
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
data = ka.load_data(S + 'data_all.json'); items = ka.item_table(data)
by_tpl = {(('weapon' if v['weapon'] else 'chip'), v['tpl']): v for v in items.values()}
tag = sys.argv[1]; names = sys.argv[2:] or ['vampirization', 'thorn', 'remission', 'bazooka', 'meteorite']
C = collections.defaultdict(collections.Counter); nf = 0
for side in (1, 2):
    p = S + '%s_h2h_%d.log' % (tag, side)
    if not os.path.exists(p): continue
    for fid in re.findall(r'^fight (\d+) ', open(p).read(), re.M):
        q = S + 'r16_%s.json' % fid
        if not os.path.exists(q): continue
        nf += 1
        dd = json.load(open(q))['fight']['data']; L = {l['id']: l for l in dd['leeks']}
        cur = None; cast = None; held = {}
        def close():
            global cast
            if cast is None: return
            g, name, tg, heal, dmg = cast
            c = C[(name, g)]; c['casts'] += 1; k = collections.Counter(tg.values())
            c['ally'] += k['ally']; c['enemy'] += k['enemy']; c['heal'] += heal; c['any_ally'] += k['ally'] > 0; c['dmg_enemy'] += dmg[0]; c['dmg_ally'] += dmg[1]; c['multi'] += dmg[2] >= 2
            cast = None
        for a in dd['actions']:
            c = a[0]
            if c == 7: close(); cur = a[1]
            elif c == 13: held[cur] = a[1]
            elif c in (12, 16):
                close()
                if cur in L and not L[cur].get('summon'):
                    it = by_tpl.get(('chip', a[1])) if c == 12 else by_tpl.get(('weapon', held.get(cur)))
                    if it: cast = ['cand' if L[cur]['team'] == side else 'live', it['name'], {}, 0, [0, 0, 0]]
            elif c in (301, 302) and cast is not None and len(a) > 5 and a[4] in L and cur in L and a[4] != cur:
                cast[2][a[4]] = 'ally' if L[a[4]]['team'] == L[cur]['team'] else 'enemy'
            elif c == 103 and cast is not None and a[1] in L: cast[3] += a[2]
            elif c == 101 and cast is not None and a[1] in L and cur in L and a[1] != cur:
                if L[a[1]]['team'] == L[cur]['team']: cast[4][1] += a[2]
                else:
                    cast[4][0] += a[2]
                    if not L[a[1]].get('summon'): cast[4][2] += 1
            elif c in (8, 10): close()
        close()
print('%s: %d fights' % (tag, nf))
for n in names:
    for g in ('cand', 'live'):
        c = C.get((n, g))
        if not c: continue
        k = c['casts']
        print('  %-14s %-5s casts %4d (%.1f a fight) | heal per cast %4.0f | other entities buffed per cast: allies %.2f enemies %.2f | covers an ally %2.0f%% | damage per use: enemies %4.0f allies %3.0f | 2+ leeks %2.0f%%' % (
            n, g, k, k / max(1, nf), c['heal'] / k, c['ally'] / k, c['enemy'] / k, 100.0 * c['any_ally'] / k, c['dmg_enemy'] / k, c['dmg_ally'] / k, 100.0 * c['multi'] / k))
