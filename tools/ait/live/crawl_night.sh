#!/bin/bash
# crawl_night.sh <out dir> <night> <HHMM UTC start> [tournament id=14] [known fight id=55165643]
# Waits until HHMM UTC, finds the newest fight id, then runs 4 follow.py walkers (stride 4) from 300 ids before it.
# Each walker exits on its own when the night's progress is done. Kill them by PID (never pkill -f).
OUT=$1; NIGHT=$2; AT=$3; T=${4:-14}; KNOWN=${5:-55165643}
D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
until [ "$(date -u +%H%M)" -ge "$AT" ]; do sleep 20; done
F=$(python3 "$D/frontier.py" "$KNOWN"); START=$((F - 300))
echo "start $START (frontier $F)" > "$OUT/../go.log"
for k in 0 1 2 3; do OUT="$OUT" TOURN=$T NIGHT=$NIGHT nohup python3 -u "$D/follow.py" $START $k 4 > "$OUT/../follow_$k.log" 2>&1 & done
