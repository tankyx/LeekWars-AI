# rig_r5g_pair.sh <tagA> <tagB> <suffix>: 8+8 fights for each tag vs r5c, 2 fights generating at once
cd /home/ubuntu/LeekWars-AI
bash data/ait/rig_r5g.sh $1 a 8 $3 & bash data/ait/rig_r5g.sh $2 a 8 $3; wait
bash data/ait/rig_r5g.sh $1 b 8 $3 & bash data/ait/rig_r5g.sh $2 b 8 $3; wait
echo done > data/ait/pair_$1_$2_$3.done
