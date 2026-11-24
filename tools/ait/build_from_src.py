#!/usr/bin/env python3
"""build_from_src.py <out file> [NAME=value ...]: bundle V10/src (tools/v10_build.py) into <out file> with module-level
switches overridden. Each NAME must be assigned exactly once at the start of a line in the bundle.

  python3 tools/ait/build_from_src.py V10/ab/ait_src.py CPU_STOP=3000 SUMMONS=True AIR_SWING=True EXACT_OTHERS=2 CHIP_AIM=True WARM_FRAC=0.85
"""
import os, re, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
out = os.path.abspath(sys.argv[1])
env = dict(os.environ, V10_OUT=out)
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'v10_build.py')], check=True, env=env, stdout=subprocess.DEVNULL)
s = open(out).read()
for a in sys.argv[2:]:
    k, v = a.split('=', 1)
    pat = re.compile(r'^(%s) = [^\n#]*?(\s*#[^\n]*)?$' % re.escape(k), re.M)
    assert len(pat.findall(s)) == 1, 'switch %s: %d assignments' % (k, len(pat.findall(s)))
    s = pat.sub(lambda m: '%s = %s%s' % (k, v, m.group(2) or ''), s)
compile(s, out, 'exec')
open(out, 'w').write(s)
print('built %s (%d bytes) with %s' % (out, len(s), ' '.join(sys.argv[2:]) or 'default switches'))
