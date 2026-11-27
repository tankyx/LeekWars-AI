#!/bin/bash
# build_r3.sh [out]: rebuilds the round 3 (free-for-all) candidate of 2026-11-25 from V10/ab/ait_r2f.py:
#   kit fixes (b_laser heals its target, lightninger's flat self-heal) -> first-turn budget 30% -> 60% ->
#   free-for-all scoring -> focus on the weakest enemy in reach -> self chips in the order that pays.
# Default output V10/ab/ait_r3x.py. Upload = minified copy on 10.0/V10/v10_ait.py (owner's word).
set -e
cd "$(dirname "$0")/../.."
OUT="${1:-V10/ab/ait_r3x.py}"
T=$(mktemp -d)
python3 tools/ait/mk_r3.py "${BASE:-V10/ab/ait_r2f.py}" "$T/1.py" > /dev/null
sed 's/^COLD_FRAC = 0.30$/COLD_FRAC = 0.60/' "$T/1.py" > "$T/2.py"
grep -q '^COLD_FRAC = 0.60$' "$T/2.py"
python3 tools/ait/mk_ffa.py "$T/2.py" "$T/3.py" > /dev/null
python3 tools/ait/mk_tgt.py "$T/3.py" "$T/4.py" > /dev/null
python3 tools/ait/mk_self.py "$T/4.py" "$OUT" > /dev/null
rm -rf "$T"
echo "built $OUT ($(wc -c < "$OUT") bytes)"
