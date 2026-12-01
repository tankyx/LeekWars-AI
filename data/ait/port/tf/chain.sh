cd /home/ubuntu/LeekWars-AI
export AIT_DIR=data/ait/port/tf/ AIT_TEMPLATE=tpl_team4.json AIT_COPIES=x
N=10.0/V10/v10_chk_modest.py; O=10.0/V10/v10_chk_modesm.py; T=10.0/V10/v10_chk_tmimic.py
python3 -u tools/ait/srv_test16.py $N 8 mirror $O 1 > data/ait/port/tf/farm_a.txt 2>&1
python3 -u tools/ait/srv_test16.py $O 8 mirror $N 1 > data/ait/port/tf/farm_b.txt 2>&1
AIT_TURRET1=$T AIT_TURRET2=$T python3 -u tools/ait/srv_test16.py $N 8 mirror $O 2 > data/ait/port/tf/team_a.txt 2>&1
AIT_TURRET1=$T AIT_TURRET2=$T python3 -u tools/ait/srv_test16.py $O 8 mirror $N 2 > data/ait/port/tf/team_b.txt 2>&1
echo done > data/ait/port/tf/chain.done
