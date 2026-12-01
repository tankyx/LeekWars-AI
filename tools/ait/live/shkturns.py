import sys, json, glob, collections
d, us = sys.argv[1], sys.argv[2]
C = collections.Counter()
for fn in glob.glob(d + '/*.json'):
    j = json.load(open(fn)); f = j.get('fight') or j; dd = f.get('data')
    if not dd: continue
    me = [l['id'] for l in dd['leeks'] if not l.get('summon') and l.get('name') == us]
    if not me: continue
    me = me[0]; cur = None; ev = None
    def fl():
        if ev is None: return
        C['turns'] += 1
        s = ev['slow']; dm = ev['dmg']
        if s: C['slow_turns'] += 1; C['slow_casts'] += s
        if s and not dm: C['slow_no_dmg'] += 1
        if s >= 2: C['slow2'] += 1
        if ev['tranq']: C['tranq_turns'] += 1
        if not dm: C['no_dmg'] += 1
    for a in dd['actions']:
        if a[0] == 7:
            fl(); cur = a[1]; ev = {'slow': 0, 'tranq': 0, 'dmg': 0} if cur == me else None
        elif ev is not None and a[0] == 12:
            if a[1] == 55: ev['slow'] += 1
            if a[1] == 57: ev['tranq'] += 1
        elif ev is not None and a[0] == 101 and a[1] != me: ev['dmg'] += a[2]
        elif a[0] == 5 and a[1] == me: fl(); ev = None
    fl()
print(dict(C))
