cd /home/ubuntu/LeekWars-AI
# rig_r6.sh <tag> <opp path> <n> <out>: candidate 10.0/V10/v10_chk_<tag>.py vs <opp> on the round 6 template (1 v 1), as team 1
export AIT_DIR=data/ait/ AIT_TEMPLATE=get_12_n2.json AIT_COPIES=x
python3 -u tools/ait/srv_test16.py 10.0/V10/v10_chk_$1.py $3 mirror $2 0 > data/ait/srv_r6/$4.txt 2>&1; echo done > data/ait/srv_r6/$4.done
