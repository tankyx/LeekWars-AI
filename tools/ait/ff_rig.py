"""ff_rig.py <rig txt> [...]: friendly fire per AI file in server-rig fights (srv_test16.py output + its saved r16_<id>.json):
damage a team's entities dealt to their own side (leeks, bulbs, turret) against what they dealt the other side."""
import json, os, re, sys, collections
C = collections.defaultdict(collections.Counter)
for txt in sys.argv[1:]:
    d_ = os.path.dirname(txt); lines = open(txt).read().splitlines()
    files = {}
    for l in lines:
        m = re.match(r'\s+team 1 \((\S+)\) alive at end: \d+ \| team 2 \((\S+)\)', l)
        if m: files = {1: m.group(1), 2: m.group(2)}
    for fid in re.findall(r'^fight (\d+)', '\n'.join(lines), re.M):
        p = os.path.join(d_, 'r16_%s.json' % fid)
        if not os.path.exists(p) or not files: continue
        D = json.load(open(p))['fight']['data']; ent = {l['id']: l for l in D['leeks']}; cur = None
        for a in D['actions']:
            if a[0] == 7: cur = a[1]
            elif a[0] in (101, 107) and cur in ent and a[1] in ent and a[1] != cur and ent[cur].get('type') != 2:
                t = ent[cur]['team']; k = 'own' if ent[a[1]]['team'] == t else 'foe'
                C[files[t]][k] += a[2]
for f, c in C.items():
    print('%-28s own side %6d | enemies %6d | own share %.1f%%' % (f, c['own'], c['foe'], 100.0 * c['own'] / max(1, c['own'] + c['foe'])))
