#!/bin/bash
# build_r2f.sh [out]: rebuilds the AI tournament file of 2026-11-24 (round 2) from V10/ab/ait_r2a.py:
#   wide refactor with the budget at 85% (extra end cells / targets off) -> air swings -> exact replies for 2 non-focus
#   enemies -> chip aim. Default output V10/ab/ait_r2f.py. Upload = minified copy on 10.0/V10/v10_ait.py (owner's word).
set -e
cd "$(dirname "$0")/../.."
OUT="${1:-V10/ab/ait_r2f.py}"
T=$(mktemp -d)
python3 tools/ait/mk_wide.py "$T/1.py" WIDE_ENDS=False MULTI_TARGET=0 MAX_BULB_TARGETS=3 > /dev/null
python3 tools/ait/mk_air.py "$T/1.py" "$T/2.py" > /dev/null
python3 tools/ait/mk_exact.py "$T/2.py" "$T/3.py" EXACT_OTHERS=2 > /dev/null
python3 tools/ait/mk_chip.py "$T/3.py" "$OUT" > /dev/null
rm -rf "$T"
echo "built $OUT ($(wc -c < "$OUT") bytes)"
