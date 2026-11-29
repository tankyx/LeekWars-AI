#!/usr/bin/env python3
"""v11_port.py <patcher.py> [NAME=value ...] [--dry]: apply a one-file V10 patch script to the V11 sources.

The tournament patchers (tools/ait/mk_*.py) edit one V10 file by exact string replacement (`rep(a, b, n)`). This runs
such a patcher with its rep() redirected to V11/src/NN_*.py: each anchor must occur in exactly one module, n times
there. Pass the switch values that keep the ladder behaviour (V11 rule: every switch's file default is the ladder
value); the fight-type values go in V11/src/88_profile.py PROFILES. --dry checks every anchor and writes nothing;
--skip=<text> leaves out the replacements whose anchor contains <text> (code V11 restructured: port those by hand).

    python3 tools/v11_port.py tools/ait/mk_r6.py PASSIVE=False REPLY_BUFF=False EXCH_W=0 FIRE_PULL=0 PASS_PULL=0
    python3 tools/v11_build.py --from-src
"""
import glob, os, sys, ast
HERE = os.path.dirname(os.path.abspath(__file__))
# V10 tournament text -> its V11 form (lines that the V11 merge rewrote); applied to an anchor and its replacement
# only when the anchor is not found as written
ALIASES = [
    ("        A = snapshot(m, [x for x in mine if not x.summoned])\n",
     "        A = snapshot(m, [x for x in mine if not x.summoned] if SUMMONS else mine)\n"),
]
SRC = os.path.join(os.path.dirname(HERE), 'V11', 'src')


def main():
    skip = [a[7:] for a in sys.argv[1:] if a.startswith('--skip=')]   # anchors containing this text: ported by hand
    args = [a for a in sys.argv[1:] if a != '--dry' and not a.startswith('--skip=')]
    dry = '--dry' in sys.argv
    patcher, sw_args = args[0], args[1:]
    mods = {p: open(p).read() for p in sorted(glob.glob(os.path.join(SRC, '*.py')))}
    code = open(patcher).read()
    log = []

    def rep(a, b, n=1):
        if any(k in a for k in skip):
            log.append('(skipped)'); print('skipped: %r' % a[:80]); return
        if not any(a in s_ for s_ in mods.values()):
            for x, y in ALIASES:
                if x in a:
                    a = a.replace(x, y); b = b.replace(x, y)
        hits = [(p, s.count(a)) for p, s in mods.items() if a in s]
        assert len(hits) == 1 and hits[0][1] == n, ('anchor in %s (want %d once): %r' % (
            [(os.path.basename(p), k) for p, k in hits], n, a[:100]))
        p = hits[0][0]
        mods[p] = mods[p].replace(a, b)
        log.append(os.path.basename(p))

    # the patcher's own file I/O and rep() are replaced; everything else (switch dict, helper text) runs as written
    code = code.replace("src = open(sys.argv[1]).read()", "src = ''", 1)
    code = code.replace("def rep(", "def _rep_unused(", 1)
    code = code.replace("ast.parse(src)\n", "", 1)
    code = code.replace("open(sys.argv[2], 'w').write(src)\n", "", 1)
    code = code.replace("print('wrote', sys.argv[2], len(src), sw)\n", "print('ported', sw)\n", 1)
    g = {'__name__': '__port__', 'rep': rep}
    saved = sys.argv
    sys.argv = [patcher, 'IN', 'OUT'] + sw_args
    try:
        exec(compile(code, patcher, 'exec'), g)
    finally:
        sys.argv = saved
    for p, s in mods.items():
        ast.parse(s)
    changed = sorted(set(log) - {'(skipped)'})
    print('%d replacements in %s' % (len(log), ', '.join(changed)))
    if not dry:
        for p in mods:
            if os.path.basename(p) in changed:
                open(p, 'w').write(mods[p])


if __name__ == '__main__':
    main()
