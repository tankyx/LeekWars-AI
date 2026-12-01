# rig_r5h_same.sh <wait file> <tag> <suffix1> <suffix2> [n]: after <wait file>, 2 x (n a + n b) fights of <tag> vs r5g2, 2 fights at once
cd /home/ubuntu/LeekWars-AI
until [ -f "$1" ]; do sleep 10; done
N=${5:-8}
bash data/ait/rig_r5h.sh $2 a $N $3 & bash data/ait/rig_r5h.sh $2 b $N $3; wait
bash data/ait/rig_r5h.sh $2 a $N $4 & bash data/ait/rig_r5h.sh $2 b $N $4; wait
echo done > data/ait/same_$2_$3_$4.done
