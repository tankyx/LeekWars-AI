"""judge_offline.py: score position judges on replayed fights before any fight test (the phase-0 gate).

    python3 tools/race/judge_offline.py <name>=<glob of fight files> [<name>=<glob> ...] [--limit N] [--every K]

For every turn start of either main leek of a 1v1 fight (tools/race/phase0.replay), scores the position with:
  vnet          the live value model (V11/v11.py)
  life_frac     our life fraction - theirs
  life_lead     the live life leaf: 0.5 + (our life - queued poison - theirs) / (2 x the larger max life)
  race_h<H>     the V11 judge's race (race_duel copied from V11/src/60_search.py) with a horizon of H rounds
  ablations     race_h<H> without buffs / without the TP split / without shields on the board
and prints the AUC of wins vs losses per data set and turn bucket. The race rows are built the way V11's judge builds
them (kit numbers at base and current stats, shields and poison on the board) from the replayed state.
"""
import argparse, glob, gzip, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import phase0

import race_v11
G = race_v11.__dict__
race_duel = race_v11.race_duel
E_DMG, E_HEAL, E_REL, E_ABS, E_PSN, E_NOVA = 1, 2, 5, 6, 13, 30
BUFF_T = {3, 38, 39, 40, 52, 22, 44}          # STR / MAG / SCI / power / WIS buffs (raw and relative)


def kit_at(items, tp, st):
    """V11 _kit_at on phase0 items: (direct, hits, poison, nova, heal, sab, srel, sht, bt, hf)."""
    ms, mm, mn, mw, mr = [1 + max(0, x) / 100.0 for x in st]
    att = (0.0, 0, 0.0, 0.0); best = 0.0; heal = 0.0; sab = srel = 0.0; sht = bt = 1; hf = 0.0
    for it in items:
        if it['cost'] <= 0:
            continue
        mu = it['uses'] if it['uses'] > 0 else 99
        uses = min(mu, tp // it['cost'])
        if uses <= 0:
            continue
        d = p = n = h = ab = rl = 0.0; sl = 1
        for t, v1, v2, turns in it['fx']:
            a = v1 + v2 / 2.0
            if t == E_DMG: d += a * ms
            elif t == E_PSN: p += a * max(1, turns or 1) * mm
            elif t == E_NOVA: n += a * mn
            elif t == E_HEAL and not it['weapon']: h += a * mw
            elif t == E_ABS: ab += a * mr; sl = max(sl, turns or 1)
            elif t == E_REL: rl += a * mr; sl = max(sl, turns or 1)
            elif t in BUFF_T: bt = max(bt, turns or 1)
        rate = (1.0 / it['cd']) if (not it['weapon'] and it['cd'] > 0) else float(uses)
        if (d + p + n) * rate > best:
            best = (d + p + n) * rate; att = (d * rate, rate if d > 0 else 0, p * rate, n * rate)
        if h > 0:
            cd = it['cd']
            ht_ = h * min(1, uses) / float(cd) if cd > 0 else h * uses
            if ht_ > heal:
                heal = ht_; hf = min(1.0, it['cost'] * (1.0 / cd if cd > 0 else uses) / float(tp))
        if (ab > 0 or rl > 0) and not it['weapon']:
            cov = min(1.0, sl / float(it['cd'])) if it['cd'] > 0 else 1.0
            sab += ab * cov; srel += rl * cov; sht = max(sht, sl)
    return att + (heal, sab, srel, sht, bt, hf)


def row(S, l, abl=()):
    base = (l.get('strength', 0), l.get('magic', 0), l.get('science', 0), l.get('wisdom', 0), l.get('resistance', 0))
    now = (S['str'], S['mag'], l.get('science', 0), S['wis'], S['res'])
    tp = max(1, int(l.get('tp', 18)))
    k = kit_at(S['kit'], tp, base)
    kb = kit_at(S['kit'], tp, now) if now != base and 'nobuff' not in abl else k
    pf = sum(t * min(n, 64) for t, n in S['psn'])
    ab = 0.0 if 'noshield' in abl else sum(x[0] for x in S['abs'])
    rl = 0.0 if 'noshield' in abl else sum(x[0] for x in S['rel'])
    hf = 0.0 if 'nosplit' in abl else k[9]
    return (S['life'] - pf, S['max'], k[0], k[1], k[2], k[3], k[4], max(0.0, ab), max(0.0, rl), k[7],
            0.0, 0.0, kb[0], kb[2], kb[3], kb[4], kb[8] if kb is not k else 0, hf)


def auc(pairs):
    return phase0.auc(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sets', nargs='+'); ap.add_argument('--limit', type=int, default=600); ap.add_argument('--every', type=int, default=2)
    a = ap.parse_args()
    value, nmu = phase0.load_vnet()
    HS = (1, 2, 3, 5, 10, 30)
    ABL = (('nobuff',), ('nosplit',), ('noshield',))
    for spec in a.sets:
        name, pat = spec.split('=', 1)
        fs = sorted(glob.glob(pat)); random.Random(1).shuffle(fs); fs = fs[:a.limit]
        rows = []
        for p in fs:
            try:
                f = json.load(gzip.open(p, 'rt')) if p.endswith('.gz') else json.load(open(p))
                f = f.get('fight', f) if 'data' not in f else f
                if f.get('type') not in (0, None):
                    continue
                leeks = {l['id']: l for l in f['data']['leeks']}
                ss = phase0.replay(f)
            except Exception:
                continue
            for s in ss[::a.every]:
                A, B = s['A'], s['B']; la, lb = leeks[s['me']], leeks[s['op']]
                r = dict(y=s['y'], T=s['T'], vnet=value(s['x'][:nmu]), life_frac=s['hpa'] - s['hpb'])
                pa = sum(t * min(n, 64) for t, n in A['psn']); pb = sum(t * min(n, 64) for t, n in B['psn'])
                r['life_lead'] = 0.5 + 0.5 * (max(0.0, A['life'] - pa) - max(0.0, B['life'] - pb)) / max(1.0, A['max'], B['max'])
                ra, rb = row(A, la), row(B, lb)
                for H in HS:
                    G['TEAM_ROUNDS'] = H
                    r['race_h%d' % H] = race_duel(ra, rb)
                G['TEAM_ROUNDS'] = 3
                for ab in ABL:
                    r['h3_' + ab[0]] = race_duel(row(A, la, ab), row(B, lb, ab))
                G['TEAM_ROUNDS'] = 30
                for ab in ABL:
                    r['h30_' + ab[0]] = race_duel(row(A, la, ab), row(B, lb, ab))
                rows.append(r)
        keys = [k for k in rows[0] if k not in ('y', 'T')] if rows else []
        print('\n== %s: %d fights, %d positions (draw share %.2f)' % (name, len(fs), len(rows), sum(r['y'] == 0.5 for r in rows) / max(1, len(rows))))
        bk = (('all', 0, 99), ('T1-3', 0, 3), ('T4-8', 4, 8), ('T9-15', 9, 15), ('T16+', 16, 99))
        print('%-14s' % 'judge' + ''.join('%9s' % b[0] for b in bk))
        for k in keys:
            print('%-14s' % k + ''.join('%9.3f' % auc([(r[k], r['y']) for r in rows if lo <= r['T'] <= hi]) for _, lo, hi in bk))


if __name__ == '__main__':
    main()
