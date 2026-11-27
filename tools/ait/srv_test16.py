"""srv_test16.py <server ai path> <n> mirror <opponent ai path> [scenario type]: free test fights on prod, 8 v 8, two test leeks of each round-2 build (template of 09:30 UTC 11-24) per side.
AIT_TEMPLATE=<file in data/ait> picks another template, AIT_COPIES=x one leek of each build a side (round 4: 4 v 4).
AIT_TURRET1 / AIT_TURRET2 = AI path of team 1 / team 2's turret (scenario type 2 has turrets; unset = default turret AI)."""
import os
import sys, json, time, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lw_api import LWSession
S = os.environ.get('AIT_DIR') or (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ait') + '/')
P = sys.argv[1]; n = int(sys.argv[2]); MODE = sys.argv[3] if len(sys.argv) > 3 else 'mirror'; P2 = sys.argv[4] if len(sys.argv) > 4 else P; STYPE = int(sys.argv[5]) if len(sys.argv) > 5 else 1; lw = LWSession('main')
T = json.load(open(S + os.environ.get('AIT_TEMPLATE', 'get_8_audit.json'))); T = T.get('tournament', T)
items = json.load(open(S + 'data_all.json'))['data']['items']
def nm(i): return (items.get(str(i)) or {}).get('name', '?%s' % i).replace('chip_', '').replace('weapon_', '')
made = []
import signal
signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))     # kill / timeout: the finally block still deletes the test leeks
def mk(name, L):
    lid = lw.post('/test-leek/new', name=name).get('id')
    if not lid: return None
    made.append(lid)
    data = dict(name=name, level=L['level'], life=L['life'], strength=L['strength'], wisdom=L['wisdom'], agility=L['agility'], resistance=L['resistance'],
                science=L['science'], magic=L['magic'], frequency=L['frequency'], tp=L['tp'], mp=L['mp'], chips=L['chips'], weapons=L['weapons'],
                cores=L['cores'], ram=L['ram'], skin=1, hat=None)
    r = lw.post('/test-leek/update', id=lid, data=json.dumps(data))
    if isinstance(r, dict) and r.get('error'): print('update', name, str(r)[:200])
    return lid
try:
    ours = [mk('a%d%s' % (k, c), L) for c in os.environ.get('AIT_COPIES', 'xy') for k, L in enumerate(T['template']['leeks'])]
    print('our test leeks', ours)
    theirs = [mk('b%d%s' % (k, c), L) for c in os.environ.get('AIT_COPIES', 'xy') for k, L in enumerate(T['template']['leeks'])] if MODE == 'mirror' else None
    print('their test leeks', theirs)
    for k in range(n):
        sid = lw.post('/test-scenario/new', name='r2%d' % (int(time.time()) % 100000)).get('id')
        try:
            print('update', str(lw.post('/test-scenario/update', id=sid, data=json.dumps(dict({'type': STYPE, 'map': None, 'ai': P}, **({k: v for k, v in (('turret_ai_team1', os.environ.get('AIT_TURRET1')), ('turret_ai_team2', os.environ.get('AIT_TURRET2'))) if v})))))[:100])
            for lid in ours:
                r = lw.post('/test-scenario/add-leek', scenario_id=sid, leek=lid, team=0, ai=P)
                if isinstance(r, dict) and r.get('error'): print('add', str(r)[:150])
            if theirs and all(theirs):
                for lid in theirs:
                    r = lw.post('/test-scenario/add-leek', scenario_id=sid, leek=lid, team=1, ai=P2)
                    if isinstance(r, dict) and r.get('error'): print('add', str(r)[:150])
            else:
                for b in (-1, -2, -3, -4): lw.post('/test-scenario/add-leek', scenario_id=sid, leek=b, team=1, ai=-2)
            r = lw.post('/ai/test-scenario', scenario_id=sid, ai_id=P); fid = r.get('fight')
            if not fid: print('start refused', str(r)[:200]); continue
            for i in range(150):
                time.sleep(4); ft = lw.get('/fight/get/%d' % fid); ft = ft.get('fight', ft)
                if ft.get('status') == 2: break
            logs = lw.get('/fight/get-logs/%d' % fid); s = json.dumps(logs)
            json.dump({'fight': ft, 'logs': logs}, open(S + 'r16_%d.json' % fid, 'w'))
            d = ft['data']; ent = {l['id']: l for l in d['leeks']}
            print('fight', fid, 'type', ft.get('type'), 'context', ft.get('context'), 'winner', ft.get('winner'), 'turns', max([a[1] for a in d['actions'] if a[0] == 6] or [0]),
                  '| V10 errors', s.count('V10 error') + s.count('bulb error') + s.count('summon error') + s.count('BOSS error') + s.count('support error') + s.count('opp error') + s.count('fallback error'), '| cuts', s.count('too_much_ops'),
                  '| other errors', len(re.findall(r'\[\d+, [38], ', s)))
            use = collections.defaultdict(collections.Counter); cur = None; errs = collections.Counter()
            for a in d['actions']:
                if a[0] == 7: cur = a[1]
                pass
            # chips / weapons by template id in actions are internal ids: count by kind only
            dead = set(a[1] for a in d['actions'] if a[0] == 5)
            cur = None; cnt = collections.defaultdict(collections.Counter)
            for a in d['actions']:
                if a[0] == 7: cur = a[1]
                elif a[0] == 10: cnt[cur]['move'] += 1
                elif a[0] == 12: cnt[cur]['chip'] += 1
                elif a[0] == 16: cnt[cur]['weapon'] += 1
                elif a[0] == 9: cnt[cur]['summon'] += 1
                elif a[0] == 1002: cnt[cur]['ERR1002'] += 1
            tdm = collections.Counter(); cur = None
            for a in d['actions']:
                if a[0] == 7: cur = a[1]
                elif a[0] in (101, 107, 108, 110) and cur in ent and a[1] in ent and ent[a[1]].get('team') != ent[cur].get('team'): tdm[ent[cur].get('team')] += a[2]
            print('   damage dealt: team 1 %d | team 2 %d | 1002s: %s | summons: team1 %d team2 %d' % (tdm[1], tdm[2], sum(c['ERR1002'] for c in cnt.values()),
                  sum(1 for l in ent.values() if l.get('summon') and l.get('team') == 1), sum(1 for l in ent.values() if l.get('summon') and l.get('team') == 2)))
            xl = re.findall(r'V10X T\d+ [^"]*', s)
            print('   V10X lines %d | atk %d | adv %d | opp %d | opp errors %d' % (len(xl), sum(1 for x in xl if re.match(r'V10X T\d+ atk ', x)), sum(1 for x in xl if re.match(r'V10X T\d+ adv ', x)), sum(1 for x in xl if 'opp:' in x), s.count('V10 opp error')))
            for x in [x for x in xl if 'opp:' in x][:5]: print('     ', x[:200])
            for m in re.findall(r'V10 error[^"]*|bulb error[^"]*|summon error[^"]*|BOSS error[^"]*', s)[:8]: print('   !!', m[:220])
            for m in [x for x in re.findall(r'V10X T\d+ [^"]*', s) if 'sup:' in x][:6]: print('   ', m[:210])
            print('   lines with sum: %d, with sup: %d, support errors: %d' % (len([x for x in re.findall(r'V10X T\d+ [^"]*', s) if 'sum:' in x]), len([x for x in re.findall(r'V10X T\d+ [^"]*', s) if 'sup:' in x]), s.count('V10 support error')))
            print('   team 1 (%s) alive at end: %s | team 2 (%s) alive: %s' % (P, sum(1 for a in [0] for i, l in ent.items() if l.get('team') == 1 and not l.get('summon') and i not in dead), P2, sum(1 for i, l in ent.items() if l.get('team') == 2 and not l.get('summon') and i not in dead)))
            ko = [int(x) for x in re.findall(r'V10K T\d+ cpu search -?\d+ ms, turn -?\d+ ms, ops (\d+)', s)]
            if ko: print('   turn ops: n %d median %dk max %dk, turns >= 5M: %d' % (len(ko), sorted(ko)[len(ko) // 2] // 1000, max(ko) // 1000, sum(o >= 5000000 for o in ko)))
        finally:
            try: lw.call('DELETE', '/test-scenario/delete', id=sid)
            except Exception: pass
finally:
    for lid in made:
        try: lw.call('DELETE', '/test-leek/delete', id=lid)
        except Exception as ex: print('test leek not deleted', lid, ex)
    print('test leeks deleted:', len(made))
