"""r5_rig.py <srv rig txt | local team_ab dir> ...: round 5 (4 v 4) hard stats per AI file in rig fights.

Server rigs: srv_test16.py output txt (team 1 / team 2 file per fight) + its r16_<id>.json. Local: team_ab.py ab output
dirs (<i>.json with a_team, actions, leeks; the files come from the first line of <dir>/../<name>.txt if given as
dir=Afile,Bfile). Per file: results, team damage dealt by kind (direct 101 / nova 107 / poison 110) on enemy LEEKS,
damage on enemy summons, damage by its own summons, heals, summons cast; per build (by life) direct damage on enemy
leeks, heal on allies, casts of the round-5 levers (lightning_bulb, explorer_rifle, poison weapons)."""
import json, os, re, sys, glob, collections
it = json.load(open('data/ait/data_all.json'))['data']
CT = {x['template']: x['name'] for x in it['chips'].values()}; WT = {x['template']: x['name'] for x in it['weapons'].values()}
BUILD = {1493: 0, 1777: 1, 1417: 2, 1921: 3}
LEVERS = ('lightning_bulb', 'explorer_rifle', 'revoked_m_laser', 'gazor', 'arsenic', 'lightninger', 'covid', 'plague',
          'transmutation', 'dome', 'rage', 'seven_league_boots', 'brainwashing')
TOT = collections.defaultdict(collections.Counter); BLD = collections.defaultdict(collections.Counter)
CAST = collections.defaultdict(collections.Counter); RES = collections.defaultdict(collections.Counter)
NF = collections.Counter(); NL = collections.Counter()


def fight(actions, leeks, files, winner_team):
    """files: team number (1 / 2) -> label."""
    ent = {l['id']: l for l in leeks}
    for t, f in files.items():
        NF[f] += 1
        RES[f]['W' if winner_team == t else ('D' if winner_team not in (1, 2) else 'L')] += 1
        for l in leeks:
            if l['team'] == t and not l.get('summon'):
                NL[(f, BUILD.get(l['life'], -1))] += 1
    cur = None; held = {}
    owner = {}
    for a in actions:
        c = a[0]
        if c == 7:
            cur = a[1]
        elif c == 13:
            held[cur] = a[1]
        elif c == 12 and cur in ent:
            n = CT.get(a[1], '?'); f = files[ent[cur]['team']]
            if n in LEVERS:
                CAST[(f, BUILD.get(ent[cur]['life'], -9))][n] += 1
        elif c == 16 and cur in ent:
            n = WT.get(held.get(cur), '?'); f = files[ent[cur]['team']]
            if n in LEVERS:
                CAST[(f, BUILD.get(ent[cur]['life'], -9))][n] += 1
        elif c == 9 and cur in ent:
            TOT[files[ent[cur]['team']]]['summons'] += 1
        if c in (101, 107, 110) and a[1] in ent:
            v = ent[a[1]]; side = 3 - v['team']; f = files[side]
            k = {101: 'direct', 107: 'nova', 110: 'poison'}[c]
            if v.get('summon'):
                TOT[f]['on_summons'] += a[2]
            else:
                TOT[f][k] += a[2]
                if cur in ent and ent[cur].get('summon') and ent[cur]['team'] == side and c != 110:
                    TOT[f]['by_own_summons'] += a[2]
                if c != 110 and cur in ent and not ent[cur].get('summon') and ent[cur]['team'] == side:
                    BLD[(f, BUILD.get(ent[cur]['life'], -1))]['dmg_leeks'] += a[2]
        elif c == 103 and a[1] in ent and cur in ent:
            if ent[a[1]]['team'] == ent[cur]['team']:
                f = files[ent[cur]['team']]; TOT[f]['healed'] += a[2]
                if a[1] != cur and not ent[cur].get('summon'):
                    BLD[(f, BUILD.get(ent[cur]['life'], -1))]['heal_allies'] += a[2]


for arg in sys.argv[1:]:
    if arg.endswith('.txt'):
        d_ = os.path.dirname(arg); lines = open(arg).read().splitlines()
        cur_f = None
        for l in lines:
            m = re.match(r'fight (\d+) ', l)
            if m:
                cur_f = m.group(1); continue
            m = re.match(r'\s+team 1 \((\S+)\) alive at end: \d+ \| team 2 \((\S+)\)', l)
            if m and cur_f:
                p = os.path.join(d_, 'r16_%s.json' % cur_f)
                if os.path.exists(p):
                    ft = json.load(open(p))['fight']; D = ft['data']
                    lab = lambda s: s.split('/')[-1].replace('v10_chk_', '').replace('.py', '')
                    fight(D['actions'], D['leeks'], {1: lab(m.group(1)), 2: lab(m.group(2))}, ft.get('winner'))
                cur_f = None
    else:
        dirs, files = (arg.split('=') + [''])[:2]
        fa, fb = (files.split(',') if files else ('A', 'B'))
        for p in sorted(glob.glob(dirs + '/*.json')):
            r = json.load(open(p))
            if not r.get('actions'):
                continue
            at = r['a_team']               # 0-based team of A
            leeks = r['leeks']
            for l in leeks:
                l.setdefault('summon', l.get('summon', False))
            files_ = {at + 1: fa, 2 - at: fb}
            w = r.get('winner'); wt = (w + 1) if w in (0, 1) else 0
            fight(r['actions'], leeks, files_, wt)
for f in sorted(NF):
    n = NF[f]
    print('== %s: %d fights %s' % (f, n, dict(RES[f])))
    print('   per fight on enemy leeks: direct %.0f nova %.0f poison %.0f | on summons %.0f | by own summons %.0f | healed %.0f | summons %.1f' % (tuple(
        TOT[f][k] / n for k in ('direct', 'nova', 'poison', 'on_summons', 'by_own_summons', 'healed')) + (TOT[f]['summons'] / n,)))
    for b in (0, 1, 2, 3):
        nl = NL[(f, b)] or 1
        print('   build %d: dmg_leeks %.0f heal_allies %.0f | casts/f %s' % (b, BLD[(f, b)]['dmg_leeks'] / nl, BLD[(f, b)]['heal_allies'] / nl,
              ', '.join('%s %.1f' % (k, v / nl) for k, v in CAST[(f, b)].most_common(6))))
