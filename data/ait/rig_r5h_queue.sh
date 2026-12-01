# rig_r5h_queue.sh: wait for a pair-done file, then run the next pair
cd /home/ubuntu/LeekWars-AI
until [ -f "$1" ]; do sleep 10; done
bash data/ait/rig_r5h_pair.sh $2 $3 $4 ${5:-8}
