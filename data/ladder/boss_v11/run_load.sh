#!/bin/bash
cd /home/ubuntu/LeekWars-AI
timeout 3000 node tools/boss_squad.mjs --boss 3 --n 19 > data/ladder/boss_v11/pk19.txt 2>&1
timeout 2000 node tools/boss_squad.mjs --boss 2 --n 10 > data/ladder/boss_v11/fn10.txt 2>&1
touch data/ladder/boss_v11/run_load.done
