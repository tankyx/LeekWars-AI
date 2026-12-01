"""srv_duel.py <our leek name> <n> <out dir> <our ai path> --opp <test leek name> | --build <json file> [--opp-ai <path>]:
solo test fights on prod (free, real engine, real operation counts), ONE AT A TIME, each saved with our logs.

Our real leek (its live build and kit) plays <our ai path> - e.g. the live file 10.0/V10/v10_payou.py, or a scratch
upload (tools/ait/up.py <file> <tag> -> 10.0/V10/v10_chk_<tag>.py). The opponent is a custom test leek of the account
(--opp StrongSTR) or a temporary one made from a build file (--build: {name, level, life, strength, ..., weapons,
chips} with the item ids of a fight's `equipment`; deleted at the end), playing --opp-ai (default 10.0/V10/v10.py).
Fights go to <out dir>/<fight id>.json ({fight, logs}); `kill <pid>` cleans up (scenario and temporary leek).
Read a directory again with: srv_duel.py read <out dir> [<our leek name>]"""
import os, sys, json, time, re, signal, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LEEKS = {'Kirby54': 20443, 'GTGabi': 129288, 'Zoulman': 129295, 'Payou': 129296}
COVID_ITEM, ANTI_TPL, MANU_TPL = 152, 70, None       # effect item id of covid; action templates resolved from data


def summary(out, us='Payou'):
    import kit_audit as ka
    items = ka.item_table(ka.load_data(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'ait', 'data_all.json')))
    tpl = {v['tpl']: v['name'] for v in items.values() if not v['weapon']}
    S = collections.Counter(); n = 0
    for fn in sorted(os.listdir(out)):
        if not fn.endswith('.json'):
            continue
        d = json.load(open(os.path.join(out, fn))); ft = d['fight']
        if 'data' not in ft and 'actions' in ft:      # dump of the local generator (LW_DUMP_FULL): winner is 0-based
            ft = {'data': ft, 'winner': (d.get('winner') + 1) if d.get('winner') in (0, 1) else 0}
        dd = ft.get('data') or {}; A = dd.get('actions') or []
        me = [l for l in dd.get('leeks', []) if l['name'] == us]
        if not A or not me:
            continue
        n += 1; mid = me[0]['id']; team = me[0].get('team')
        S['W' if ft.get('winner') == team else ('D' if ft.get('winner') == 0 else 'L')] += 1
        cur = None; act = {}; left = 0; tick_phase = False; inf = 0; turn = 1
        for a in A:
            c = a[0]
            if c == 6: turn = a[1]
            elif c == 7:
                cur = a[1]; tick_phase = cur == mid; left = sum(act.values())
                if cur == mid: S['our turns'] += 1
            elif c in (301, 302) and len(a) >= 8 and a[1] == COVID_ITEM and a[5] == 13:
                if a[4] == mid:
                    act[a[2]] = a[6]; inf += 1
                elif a[3] == mid:
                    S['covid on them (casts + spreads)'] += 1
            elif c == 303 and a[1] in act:
                del act[a[1]]
            elif c == 110:
                if a[1] == mid:
                    S['poison taken'] += a[2]
                    if tick_phase and left > 0:
                        x = min(a[2], left); S['own covid damage'] += x; left -= x
                else:
                    S['poison dealt'] += a[2]
            elif c == 101:
                S['direct taken' if a[1] == mid else 'direct dealt'] += a[2]
            elif c == 12:
                nm = tpl.get(a[1], '')
                if nm in ('antidote', 'manumission', 'covid', 'liberation'):
                    S['%s by %s' % (nm, 'us' if cur == mid else 'them')] += 1
            elif c == 1002:
                S['error 1002 %s' % ('ours' if cur == mid else 'theirs')] += 1
            elif c not in (110, 103, 104, 301, 302, 303, 304, 306, 307, 308) and tick_phase:
                tick_phase = False
        S['fights infected by own covid'] += inf > 0
        s = json.dumps(d.get('logs'))
        S['V10 error'] += s.count('V10 error'); S['cut turns'] += s.count('too_much_ops')
        # reply prediction: our plan line's reply= against the life we really lost before our next turn
        S['turns'] += turn
    print('%s: %d fights  %d W / %d L / %d D' % (out, n, S['W'], S['L'], S['D']))
    for k in sorted(S):
        if k not in ('W', 'L', 'D'):
            print('   %-36s %7d   (%.1f a fight)' % (k, S[k], S[k] / max(1, n)))
    return S


if __name__ == '__main__':
    if sys.argv[1] == 'read':
        summary(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'Payou'); raise SystemExit
    from lw_api import LWSession
    name, n, out, ai = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    opt = dict(zip(sys.argv[5::2], sys.argv[6::2])); opp_ai = opt.get('--opp-ai', '10.0/V10/v10.py')
    os.makedirs(out, exist_ok=True)
    lw = LWSession('main'); made = []; sid = None
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        if '--build' in opt:
            L = json.load(open(opt['--build']))
            oid = lw.post('/test-leek/new', name=L['name']).get('id'); assert oid, 'test leek not created'
            made.append(oid)
            data = dict(name=L['name'], level=L['level'], life=L['life'], strength=L['strength'], wisdom=L['wisdom'], agility=L['agility'],
                        resistance=L['resistance'], science=L['science'], magic=L['magic'], frequency=L['frequency'], tp=L['tp'], mp=L['mp'],
                        chips=L['chips'], weapons=L['weapons'], cores=L.get('cores', 14), ram=L.get('ram', 20), skin=1, hat=None)
            r = lw.post('/test-leek/update', id=oid, data=json.dumps(data))
            if isinstance(r, dict) and r.get('error'):
                print('update', str(r)[:300])
        else:
            m = [l for l in lw.get('/test-leek/get-all')['leeks'] if l['name'] == opt['--opp']]
            assert m, 'no test leek named %s' % opt['--opp']
            oid = m[0]['id']
        sid = lw.post('/test-scenario/new', name='duel%d' % (int(time.time()) % 100000))['id']
        lw.post('/test-scenario/update', id=sid, data=json.dumps({'type': 0, 'map': None, 'ai': ai}))
        lw.post('/test-scenario/add-leek', scenario_id=sid, leek=LEEKS[name], team=0, ai=ai)
        lw.post('/test-scenario/add-leek', scenario_id=sid, leek=oid, team=1, ai=opp_ai)
        for i in range(n):
            r = lw.post('/ai/test-scenario', scenario_id=sid, ai_id=ai); fid = r.get('fight') if isinstance(r, dict) else None
            if not fid:
                print('start refused', str(r)[:200], flush=True); time.sleep(20); continue
            ft = {}
            for _ in range(150):
                time.sleep(3); ft = lw.get('/fight/get/%d' % fid); ft = ft.get('fight', ft)
                if ft.get('status') == 2:
                    break
            if ft.get('status') != 2:
                print('fight', fid, 'not finished', flush=True); continue
            logs = lw.get('/fight/get-logs/%d' % fid); s = json.dumps(logs)
            json.dump({'fight': ft, 'logs': logs}, open('%s/%d.json' % (out, fid), 'w'))
            me = [l for l in ft['data']['leeks'] if l['name'] == name][0]
            turns = max([a[1] for a in ft['data']['actions'] if a[0] == 6] or [1])
            print('fight %d (%d of %d): %s in %d turns | V10 errors %d, cuts %d | covid lines %d' % (
                fid, i + 1, n, 'WON' if ft.get('winner') == me.get('team') else ('draw' if ft.get('winner') == 0 else 'lost'), turns,
                s.count('V10 error'), s.count('too_much_ops'), s.count('V10C')), flush=True)
            for m_ in re.findall(r'V10 error[^"]*', s)[:3]:
                print('   !!', m_[:220])
    finally:
        try:
            if sid: lw.call('DELETE', '/test-scenario/delete', id=sid)
        except Exception:
            pass
        for lid in made:
            try:
                lw.call('DELETE', '/test-leek/delete', id=lid)
            except Exception as ex:
                print('test leek not deleted', lid, ex)
    summary(out, name)
