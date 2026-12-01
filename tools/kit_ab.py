"""kit_ab.py <account> <leek> <weapons A,comma> <weapons B,comma> (ITEM ids, as in the farmer inventory / leek templates: destroyer = 40, not its weapon id 9) <fights> [parallel] [ai]: local 1 v 1, the leek's real build
with weapon set A on one side and B on the other (sides swapped every fight), same AI on both. Prints wins per kit."""
import sys, os, json, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_audit as ka
from concurrent.futures import ProcessPoolExecutor
from lw_api import LWSession
acc, name, wa, wb, n = sys.argv[1:6]; par = int(sys.argv[6]) if len(sys.argv) > 6 else 2
ai = sys.argv[7] if len(sys.argv) > 7 else 'V10/ab/modes_main.py'
wa = [int(x) for x in wa.split(',')]; wb = [int(x) for x in wb.split(',')]
lw = LWSession(acc)
lid = next(int(i) for i, v in lw.farmer['leeks'].items() if v['name'] == name)
l = lw.leek(lid)
L = {k: l.get('total_' + k) for k in ('life', 'strength', 'magic', 'wisdom', 'agility', 'resistance', 'science', 'frequency', 'tp', 'mp', 'ram', 'cores')}
L['level'] = l['level']; L['chips'] = [c['template'] for c in l.get('chips') or []]; L['weapons'] = wa
rnd = random.Random(777); seeds = [rnd.randint(1, 2 ** 31 - 1) for _ in range(int(n))]
jobs = []
for i, s in enumerate(seeds):
    sc = ka.scenario({'leeks': [L]}, ai, 1, s)
    a_side = i % 2
    sc['entities'][a_side][0]['weapons'] = wa; sc['entities'][1 - a_side][0]['weapons'] = wb
    jobs.append((sc, i))
with ProcessPoolExecutor(max_workers=par) as ex:
    res = list(ex.map(ka.one_fight, jobs))
w = collections.Counter()
for i, r in enumerate(res):
    if 'error' in r: w['error'] += 1; continue
    a_side = i % 2
    w['A' if r['winner'] == a_side else ('B' if r['winner'] in (0, 1) else 'draw')] += 1
print('%s %s: A %s wins %d | B %s wins %d | draws %d | errors %d' % (acc, name, wa, w['A'], wb, w['B'], w['draw'], w['error']))
