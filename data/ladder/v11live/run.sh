#!/bin/bash
cd /home/ubuntu/LeekWars-AI
date -u +%s > data/ladder/v11live/start
python3 -u tools/garden_fast.py --per-leek 8 --inflight 1 --account main > data/ladder/v11live/solo_main.txt 2>&1
python3 -u tools/garden_fast.py --per-leek 8 --inflight 1 --account cure > data/ladder/v11live/solo_cure.txt 2>&1
python3 -u tools/drop_hunt.py --item 0 --max 10 --inflight 2 > data/ladder/v11live/farmer_main.txt 2>&1
date -u +%s > data/ladder/v11live/done
