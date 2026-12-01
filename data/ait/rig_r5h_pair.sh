# rig_r5h_pair.sh <tagA> <tagB> <suffix> [n]: n+n fights for each tag vs r5g2 (sides split), 2 fights generating at once
cd /home/ubuntu/LeekWars-AI
N=${4:-8}
bash data/ait/rig_r5h.sh $1 a $N $3 & bash data/ait/rig_r5h.sh $2 b $N $3; wait
bash data/ait/rig_r5h.sh $1 b $N $3 & bash data/ait/rig_r5h.sh $2 a $N $3; wait
echo done > data/ait/pair_$1_$2_$3.done
