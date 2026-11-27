#!/usr/bin/env python3
"""Nightly boss blocks (owner 2026-11-27: "add boss blocks to the nightly"): 8-leek squads (main + Cure) played one boss
at a time, in bulk, before the garden. The leeks load their boss loadout themselves (V11 beforeFight + setLoadout,
V11/src/89_loadout.py) - no external kit switch (tools/boss_slot.py / boss_swap.py boss are retired).

Every build change between two fights of a leek costs a restat potion, so each boss is one block and nothing else
fights main / Cure in between: this script returns only once every fight of every block is generated, and
daily_garden.py starts the garden after it. A full Fennel -> Pumpkin cycle with today's builds: main 8 potions
(3 out, 2 between, 3 back), Cure 8 (4 between, 4 back).

Steps: refresh the loadouts with the leeks' current components (tools/boss_loadouts_v11.py - stale component
references cost stats), then per block node tools/boss_squad.mjs --boss <id> --n <n>, wait until generated,
count wins (winner 1). Appends rows to data/ladder/boss_slot.csv (date, boss, fights, wins, ids) and potion /
credit counts to the log.

    python3 tools/boss_block.py --blocks fennel:10,pumpkin:20 [--reserve 20] [--dry]
"""
import argparse, csv, datetime, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lw_api import LWSession

BOSS_ID = {'fennel': 2, 'pumpkin': 3}
CSV = os.path.join(ROOT, 'data', 'ladder', 'boss_slot.csv')


def say(s):
    print('%s boss_block: %s' % (datetime.datetime.now(datetime.UTC).strftime('%H:%M:%S'), s), flush=True)


def farmer(lw):
    for _ in range(4):
        f = lw.get('/farmer/get-from-token')
        if isinstance(f, dict) and f.get('farmer'):
            return f['farmer']
        time.sleep(2)
    return {}


def stock(lw):
    f = farmer(lw); pots = f.get('potions') or {}
    pots = pots.values() if isinstance(pots, dict) else pots
    q = lambda t: sum(p.get('quantity') or 0 for p in pots if p.get('template') == t)
    return f.get('fights') or 0, q(49), q(58)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--blocks', default='fennel:10,pumpkin:20', help='"<boss>:<n>,..." played in this order')
    ap.add_argument('--reserve', type=int, default=20, help='credits kept on each account for the garden')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    lwm, lwc = LWSession('main'), LWSession('cure')
    blocks = []
    for b in a.blocks.split(','):
        if b.strip():
            name, n = b.split(':'); blocks.append((name.strip(), int(n)))
    (cm, pm, _), (cc, pc, pa) = stock(lwm), stock(lwc)
    say('credits main %d cure %d | restat potions main %d, cure %d + %d admin | blocks %s' % (cm, cc, pm, pc, pa, blocks))
    # loadouts first: current components (pk_craft may have equipped new ones just before)
    r = subprocess.run([sys.executable, '-u', os.path.join(HERE, 'boss_loadouts_v11.py')] + (['--dry'] if a.dry else []),
                       cwd=ROOT, capture_output=True, text=True, timeout=900)
    bad = [l for l in r.stdout.splitlines() if any(w in l for w in ('MISMATCH', 'FAIL', 'Traceback', 'SKIPPED', 'DIFF '))] + \
          (['exit %d %s' % (r.returncode, r.stderr.strip()[-300:])] if r.returncode else [])
    if bad:
        say('loadouts NOT refreshed cleanly - no boss fights tonight:\n  ' + '\n  '.join(bad[:8]))
        return 0
    say('loadouts refreshed%s' % (' (dry)' if a.dry else ''))
    for name, n in blocks:
        cm, _, _ = stock(lwm); cc, _, _ = stock(lwc)
        n = min(n, cm - a.reserve, cc - a.reserve)
        if n < 1:
            say('%s: no credits beyond the reserve (main %d, cure %d) - skipped' % (name, cm, cc)); continue
        if a.dry:
            say('%s: would play %d fights' % (name, n)); continue
        if name == 'pumpkin':
            subprocess.run([sys.executable, '-u', os.path.join(HERE, 'pk_progress.py'), '--log', 'batch_start'], cwd=ROOT,
                           capture_output=True, timeout=300)
        out = subprocess.run(['node', os.path.join(HERE, 'boss_squad.mjs'), '--boss', str(BOSS_ID[name]), '--n', str(n)],
                             cwd=ROOT, capture_output=True, text=True, timeout=20 * n + 300).stdout
        ids = [int(x) for x in re.findall(r'started (\d+)', out)]
        say('%s: %d fights started%s' % (name, len(ids), '' if len(ids) == n else ' (stopped: %s)' % (out.strip().splitlines() or ['?'])[-1][:200]))
        # wait until every fight is generated: the next block / the garden must not fight these leeks in between
        res = {}; t0 = time.time()
        while len(res) < len(ids) and time.time() - t0 < 3600:
            for fid in ids:
                if fid in res:
                    continue
                f = lwm.get('/fight/get/%d' % fid); f = f.get('fight', f) if isinstance(f, dict) else {}
                if f.get('status') == 2 and f.get('winner') is not None:
                    res[fid] = f.get('winner')
            if len(res) < len(ids):
                time.sleep(15)
        wins = sum(1 for w in res.values() if w == 1)
        say('%s: %d / %d generated, %d wins' % (name, len(res), len(ids), wins))
        with open(CSV, 'a', newline='') as fh:
            csv.writer(fh).writerow([datetime.date.today().isoformat(), BOSS_ID[name], len(ids), wins, ' '.join(map(str, ids))])
    (cm, pm, _), (cc, pc, pa) = stock(lwm), stock(lwc)
    say('done | credits main %d cure %d | restat potions main %d, cure %d + %d admin (returns to ladder are paid at '
        'the first garden fights)' % (cm, cc, pm, pc, pa))
    return 0


if __name__ == '__main__':
    sys.exit(main())
