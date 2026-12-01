cd /home/ubuntu/LeekWars-AI
# rig_r6b.sh <A path> <B path> <n> <out>: A as team 1 vs B, round 6 template (1 v 1)
export AIT_DIR=data/ait/ AIT_TEMPLATE=get_12_n2.json AIT_COPIES=x
python3 -u tools/ait/srv_test16.py $1 $3 mirror $2 0 > data/ait/srv_r6/$4.txt 2>&1; echo done > data/ait/srv_r6/$4.done
