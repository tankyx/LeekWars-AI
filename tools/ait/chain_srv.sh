#!/bin/bash
# chain_srv.sh <tag>: 8 v 8 server test fights of the scratch file 10.0/V10/v10_chk_<tag>.py against the live tournament
# file, 8 as team 1 then 8 as team 2 (the rig has a side bias: always read both). Logs: $AIT_DIR/<tag>_h2h_{1,2}.log.
# Start it detached: setsid nohup tools/ait/chain_srv.sh <tag> > /dev/null 2>&1 < /dev/null &
cd "$(dirname "$0")/../.." || exit 1
D="${AIT_DIR:-data/ait/}"
python3 -u tools/ait/srv_test16.py 10.0/V10/v10_chk_$1.py 8 mirror 10.0/V10/v10_ait.py > "$D$1_h2h_1.log" 2>&1
python3 -u tools/ait/srv_test16.py 10.0/V10/v10_ait.py 8 mirror 10.0/V10/v10_chk_$1.py > "$D$1_h2h_2.log" 2>&1
