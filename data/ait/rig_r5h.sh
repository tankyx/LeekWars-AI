cd /home/ubuntu/LeekWars-AI
# rig_r5h.sh <tag> a|b [n] [suffix]: candidate 10.0/V10/v10_chk_<tag>.py vs r5g2 (= the live file) as team 1 (a) or team 2 (b)
mkdir -p data/ait/srv_$1; cp -n data/ait/srv_r5g2/get_11_n2.json data/ait/srv_r5g2/data_all.json data/ait/srv_$1/ 2>/dev/null
export AIT_DIR=data/ait/srv_$1/ AIT_TEMPLATE=get_11_n2.json AIT_COPIES=x
E=10.0/V10/v10_chk_$1.py; C=10.0/V10/v10_chk_r5g2.py; N=${3:-8}; X=${4:-}
if [ "$2" = a ]; then python3 -u tools/ait/srv_test16.py $E $N mirror $C 1 > data/ait/srv_$1/x_a$X.txt 2>&1; echo done > data/ait/srv_$1/a$X.done; fi
if [ "$2" = b ]; then python3 -u tools/ait/srv_test16.py $C $N mirror $E 1 > data/ait/srv_$1/x_b$X.txt 2>&1; echo done > data/ait/srv_$1/b$X.done; fi
