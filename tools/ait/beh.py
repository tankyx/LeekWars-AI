"""beh.py <tag>: behaviour of candidate vs live sides in the server rig fights of a chain (from the saved r16 files)."""
import sys, re, json, os, collections, statistics as st
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
tag = sys.argv[1]
agg = {'cand': collections.defaultdict(list), 'live': collections.defaultdict(list)}
for side in (1, 2):
    p = S + '%s_h2h_%d.log' % (tag, side)
    if not os.path.exists(p): continue
    for fid in re.findall(r'^fight (\d+) ', open(p).read(), re.M):
        q = S + 'r16_%s.json' % fid
        if not os.path.exists(q): continue
        d = json.load(open(q)); data = d['fight']['data']; L = {l['id']: l for l in data['leeks']}
        who = {i: ('cand' if l['team'] == side else 'live') for i, l in L.items() if not l.get('summon')}
        owner = {i: (l.get('owner') if l.get('summon') else i) for i, l in L.items()}
        txt = collections.defaultdict(list)
        for farmer, ent in (d['logs'] or {}).items():
            for k in ent:
                for e in ent[k]:
                    if len(e) > 2 and isinstance(e[2], str): txt[e[0]].append(e[2])
        # real damage taken between our turns
        cur = None; turn = 1; acc = {}; taken = collections.defaultdict(dict); dmg = collections.Counter(); died = {}; kills = collections.Counter(); heal_ally = collections.Counter()
        for a in data['actions']:
            c = a[0]
            if c == 6: turn = a[1]
            elif c == 7:
                cur = a[1]
                if cur in who and cur in acc: taken[cur][acc[cur][0]] = acc[cur][1]; del acc[cur]
            elif c == 8 and a[1] in who: acc[a[1]] = [turn, 0]
            elif c == 9 and len(a) > 2: owner[a[2]] = owner.get(cur, cur)
            elif c == 101 and a[1] in L:
                src = owner.get(cur, cur)
                if a[1] in acc and L.get(cur, {}).get('team') != L[a[1]]['team']: acc[a[1]][1] += a[2]
                if src in who and L[a[1]]['team'] != L[src]['team'] and a[1] in who: dmg[src] += a[2]
            elif c == 103 and cur in who and a[1] in who and a[1] != cur and L[a[1]]['team'] == L[cur]['team']: heal_ally[cur] += a[2]
            elif c == 5 and a[1] in who:
                died[a[1]] = turn
                k = owner.get(cur, cur)
                if k in who and L[k]['team'] != L[a[1]]['team']: kills[k] += 1
        for i, lines in txt.items():
            if i not in who: continue
            g = agg[who[i]]
            for t in lines:
                m = re.match(r'V10 T(\d+) V=(-?[\d.]+) plans=(\d+) ops=(\d+) dealt=(-?\d+) end_d=(\S+) los=(\S+) reply=(-?\d+)', t)
                if m:
                    T = int(m.group(1)); g['dealt'].append(int(m.group(5))); g['end_d'].append(int(m.group(6))); g['pred'].append(int(m.group(8))); g['ops'].append(int(m.group(4))); g['plans'].append(int(m.group(3)))
                    if T in taken[i]: g['pred_m'].append(int(m.group(8))); g['real_m'].append(taken[i][T])
                m = re.match(r'V10T T\d+ stop (\d+) tables (\d+) cells (\d+) walks (\d+) allies (\d+)', t)
                if m: g['tables'].append(int(m.group(2))); g['cells'].append(int(m.group(3))); g['walks'].append(int(m.group(4)))
                if re.match(r'V10W T', t) and '->' in t: g['switch'].append(1)
                if 'ally: ' in t: g['allycast'].append(t.count('ally: '))
            g['dmg'].append(dmg[i]); g['died'].append(1 if i in died else 0); g['kills'].append(kills[i]); g['heal_ally'].append(heal_ally[i])
for s in ('cand', 'live'):
    g = agg[s]
    if not g['dealt']: continue
    m = lambda k: (sum(g[k]) / len(g[k])) if g[k] else 0
    print('%-5s leek-fights %3d | damage on leeks %5.0f | kills %.2f | died %2.0f%% | heals on allies %4.0f | turns %4d: damage planned on %2.0f%%, end distance %.1f | predicted hit %4.0f vs real %4.0f | plans median %d | search ops median %.2fM p90 %.2fM%s' % (
        s, len(g['dmg']), m('dmg'), m('kills'), 100 * m('died'), m('heal_ally'), len(g['dealt']), 100.0 * sum(x > 0 for x in g['dealt']) / len(g['dealt']), m('end_d'), m('pred_m'), m('real_m'),
        st.median(g['plans']), st.median(g['ops']) / 1e6, sorted(g['ops'])[int(.9 * len(g['ops']))] / 1e6,
        (' | strike tables %.1f, cells %.0f, walks %.0f' % (m('tables'), m('cells'), m('walks'))) if g['tables'] else '') + ((' | target switches %d' % len(g['switch'])) if g['switch'] else '') + ((' | ally casts %d' % sum(g['allycast'])) if g['allycast'] else ''))
