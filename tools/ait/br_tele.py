"""br_tele.py <dir> [<dir> ...] [name=<us>] [min_place=N]: every teleportation / inversion cast in saved free-for-all
fights ({fight, logs} files of br_night.py / br_test.py, or rig files of br_ab.py / srv_br.py).

Per cast: who (final place), turn, enemy leeks alive, caster's life, distance to the nearest enemy and enemies within
10 cells before the cast and at the end of the turn, damage dealt and kills in the rest of the turn, damage taken in
the round before and the round after. Inversion: the target's life, the enemies (of the target, us left out) within
8 cells of the cell it leaves and of the cell it lands on, the damage it takes from others before the caster's next
turn and whether it dies. Then a summary by chip and by group of casters."""
import os, sys, json, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ait.br_night import dist
TELE, INV = 37, 39          # chip templates in fight actions


def casts(dd, label):
    L = {l['id']: l for l in dd['leeks'] if not l.get('summon')}
    cell = {i: l.get('cellPos') for i, l in L.items()}; life = {i: l['life'] for i, l in L.items()}
    died = {}; dead = []; turn = 1; cur = None; out = []; open_ = []; taken_log = collections.defaultdict(list)   # leek -> [(seq, amount, by)]
    seq = 0; turn_start = {}       # leek -> seq of its last turn start

    def en(i, at=None, skip=()):
        return [j for j in L if j != i and j not in died and j not in skip and cell.get(j) is not None]

    def near(c, js):
        ds = [dist(c, cell[j]) for j in js]
        return (min(ds) if ds else None), sum(d <= 10 for d in ds), sum(d <= 8 for d in ds)

    for a in dd['actions']:
        c = a[0]; seq += 1
        if c == 6:
            turn = a[1]
        elif c == 7:
            cur = a[1]
            for o in open_:
                if o['by'] == cur and not o.get('closed'):
                    # the caster's next turn starts: close the "round after"
                    o['closed'] = True
                    o['taken_after'] = sum(x for s, x, b in taken_log[cur] if s > o['seq_end'])
                    if o['chip'] == 'inversion' and o['tgt'] is not None:
                        o['tgt_taken_others'] = sum(x for s, x, b in taken_log[o['tgt']] if s > o['seq_end'] and b != cur)
                        o['tgt_dead_next'] = o['tgt'] in died
            turn_start[cur] = seq
        elif c == 10 and a[1] in cell:
            cell[a[1]] = a[2]
        elif c == 12 and a[1] in (TELE, INV) and cur in L:
            i = cur; js = en(i); d0, n10, _ = near(cell[i], js)
            o = {'chip': 'teleportation' if a[1] == TELE else 'inversion', 'by': i, 'turn': turn, 'alive': len(js), 'life': life[i],
                 'd0': d0, 'n10_0': n10, 'dealt': 0, 'kills': 0, 'tgt': None, 'seq': seq, 'from': cell[i], 'to': a[2],
                 'taken_before': sum(x for s, x, b in taken_log[i] if s > turn_start.get(('prev', i), 0)), 'ok': a[3] if len(a) > 3 else None}
            if a[1] == TELE:
                cell[i] = a[2]
            else:
                t = [j for j in L if j != i and j not in died and cell.get(j) == a[2]]
                if t:
                    t = t[0]; o['tgt'] = t; o['tgt_life'] = life[t]; o['tgt_d'] = dist(cell[i], cell[t])
                    oth = [j for j in en(t) if j != i]
                    o['tgt_n8_before'] = near(cell[t], oth)[2]; o['tgt_n8_after'] = near(cell[i], oth)[2]
                    o['my_n8_before'] = near(cell[i], oth)[2]; o['my_n8_after'] = near(cell[t], oth)[2]
                    cell[i], cell[t] = cell[t], cell[i]
            out.append(o); open_.append(o)
        elif c in (101, 107, 110) and a[1] in L:
            t = a[1]; life[t] -= a[2]; taken_log[t].append((seq, a[2], cur))
            for o in open_:
                if o['by'] == cur and 'd1' not in o and c == 101 and t != cur:
                    o['dealt'] += a[2]
                    if t == o.get('tgt'): o['dealt_tgt'] = o.get('dealt_tgt', 0) + a[2]
        elif c in (103, 104) and a[1] in L:
            life[a[1]] += a[2]
        elif c == 5 and a[1] in L:
            dead.append(a[1]); died[a[1]] = turn; cell[a[1]] = None
            k = a[2] if len(a) > 2 else cur
            for o in open_:
                if o['by'] == k and 'd1' not in o and k == cur:
                    o['kills'] += 1
        elif c == 8 and a[1] in L:
            i = a[1]; turn_start[('prev', i)] = seq
            for o in open_:
                if o['by'] == i and 'd1' not in o:
                    if i in died or cell.get(i) is None:
                        o['d1'] = None; o['n10_1'] = 0
                    else:
                        o['d1'], o['n10_1'], _ = near(cell[i], en(i))
                    o['seq_end'] = seq
    alive = [i for i in L if i not in died]
    place = {i: ((len(alive) + 1) / 2.0 if i in alive else len(L) - dead.index(i)) for i in L}
    for o in out:
        o['place'] = place[o['by']]; o['name'] = label.get(o['by'], '?'); o['died'] = died.get(o['by'])
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float('nan')


if __name__ == '__main__':
    dirs = [x for x in sys.argv[1:] if os.path.isdir(x)]
    us = ([x[5:] for x in sys.argv[1:] if x.startswith('name=')] or ['Brocanteur'])[0]
    show = '--list' in sys.argv
    only = ([x[5:] for x in sys.argv[1:] if x.startswith('only=')] or [None])[0]      # --list: casts of this label only
    C = []; nf = 0
    for D in dirs:
        for f in sorted(os.listdir(D)):
            if not f.endswith('.json'): continue
            d = json.load(open(os.path.join(D, f)))
            if 'fight' in d and isinstance(d['fight'], dict):
                dd = d['fight'].get('data') or {}; lab = {l['id']: l['name'] for l in dd.get('leeks', []) if not l.get('summon')}
            else:
                dd = d; lab = {int(k): v for k, v in d['ai'].items()}
            if not dd.get('actions'): continue
            nf += 1
            for o in casts(dd, lab):
                o['fid'] = f[:-5]; C.append(o)
    print('%d fights, %d casts' % (nf, len(C)))
    if show:
        for o in C:
            if only and o['name'] != only:
                continue
            ex = ''
            if o['chip'] == 'inversion' and o['tgt'] is not None:
                ex = ' | target life %d at %d cells, others within 8 of it %d -> %d, of us %d -> %d, we hit it %d, others hit it %s, dead by our next turn %s' % (
                    o['tgt_life'], o['tgt_d'], o['tgt_n8_before'], o['tgt_n8_after'], o['my_n8_before'], o['my_n8_after'], o.get('dealt_tgt', 0),
                    o.get('tgt_taken_others'), o.get('tgt_dead_next'))
            print('%s %-13s %-14s place %4.1f T%-2d alive %d life %4d | nearest %s -> %s, within 10: %d -> %s | dealt %4d kills %d | taken before %4d after %s%s' % (
                o['fid'], o['chip'], o['name'][-14:], o['place'], o['turn'], o['alive'], o['life'], o['d0'], o.get('d1'), o['n10_0'], o.get('n10_1'),
                o['dealt'], o['kills'], o['taken_before'], o.get('taken_after'), ex))
    for chip in ('teleportation', 'inversion'):
        print('\n%s' % chip)
        print('  %-14s %5s %5s %6s %6s %7s %7s %7s %7s %6s %6s %7s %7s' % ('casters', 'casts', 'turn', 'alive', 'life', 'near0', 'near1', 'in10_0', 'in10_1', 'dealt', 'kill%', 'tkn bef', 'tkn aft'))
        for name, sel in (('us', lambda o: o['name'] == us), ('placed 1', lambda o: o['name'] != us and o['place'] == 1),
                          ('placed 2-3', lambda o: o['name'] != us and 1 < o['place'] <= 3), ('placed 4-10', lambda o: o['name'] != us and o['place'] > 3)):
            cs = [o for o in C if o['chip'] == chip and sel(o)]
            if not cs: continue
            print('  %-14s %5d %5.1f %6.1f %6.0f %7.1f %7.1f %7.1f %7.1f %6.0f %6.0f %7.0f %7.0f' % (
                name, len(cs), mean([o['turn'] for o in cs]), mean([o['alive'] for o in cs]), mean([o['life'] for o in cs]),
                mean([o['d0'] for o in cs]), mean([o.get('d1') for o in cs]), mean([o['n10_0'] for o in cs]), mean([o.get('n10_1') for o in cs]),
                mean([o['dealt'] for o in cs]), 100.0 * mean([o['kills'] > 0 for o in cs]), mean([o['taken_before'] for o in cs]), mean([o.get('taken_after') for o in cs])))
            if chip == 'inversion':
                ts = [o for o in cs if o['tgt'] is not None]
                if ts:
                    print('  %-14s target life %.0f at %.1f cells | others within 8 of the target %.1f -> %.1f, of the caster %.1f -> %.1f | caster hits it %.0f, others hit it %.0f, dead by the caster\'s next turn %.0f%%' % (
                        '', mean([o['tgt_life'] for o in ts]), mean([o['tgt_d'] for o in ts]), mean([o['tgt_n8_before'] for o in ts]), mean([o['tgt_n8_after'] for o in ts]),
                        mean([o['my_n8_before'] for o in ts]), mean([o['my_n8_after'] for o in ts]), mean([o.get('dealt_tgt', 0) for o in ts]),
                        mean([o.get('tgt_taken_others') for o in ts]), 100.0 * mean([o.get('tgt_dead_next') for o in ts if o.get('tgt_dead_next') is not None])))
