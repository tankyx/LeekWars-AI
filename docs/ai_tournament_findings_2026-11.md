# AI tournament findings, 2026-11-23 / 24 (week 1, rounds 1 and 2)

Written 2026-11-24 16:15 UTC, completed 16:35 UTC (final test results, source port). Numbers come from our saved real fights and from test rigs; where a figure rests on
few fights it says so. Everything here concerns the tournament file `10.0/V10/v10_ait.py`, not the ladder files.

## What is live

`10.0/V10/v10_ait.py` = `V10/ab/ait_r2f.py` minified (216,722 chars, sha1 f338b4b32ad8), uploaded 16:11:38 UTC 11-24.
Previous content (= `ait_r2e`) is in `data/ait/v10_ait_before_r2f.min.py`.

Lineage: `ait_n2` (round 1) -> `ait_r2a` (fire bulb + collar) -> `ait_r2e` (+ air swings, live 14:48 UTC) -> `ait_r2f`
(+ search budget 50% -> 85%, exact replies for 2 non-focus enemies, chip aim). Rebuild: `tools/ait/build_r2f.sh`
(patch scripts on `V10/ab/ait_r2a.py`, byte-identical to the uploaded file).

The same features are now in `V10/src` behind switches that default to off (`V10/src/85_tournament.py`: `SUMMONS`,
`AIR_SWING`, `EXACT_OTHERS`, `CHIP_AIM`; hooks in `10_items`, `60_search`, `90_main`). From source:

    python3 tools/ait/build_from_src.py <out> CPU_STOP=3000 SUMMONS=True AIR_SWING=True EXACT_OTHERS=2 CHIP_AIM=True WARM_FRAC=0.85

Checked with `tools/ait/team_ab.py equiv` (same seeds, identical action logs): switches off = the source before the
port (5 of 5) and = the ladder file `dep7_main` (3 of 3); tournament switches on = the live file (3 of 3 with the local
CPU-clock stop off; 1 of 2 with it on - that stop depends on timing, and the server's clock is frozen anyway).
The ladder files on the server are untouched.

## Results on real nights

| Night | Build | Result |
|---|---|---|
| Round 1 official (1 v 1, 200 fights) | ait_n2 | 22nd of 86, score 0.68, 0 errors |
| Round 2 warm-up 1 (8 v 8, 50 fights) | ait_n2 | 24th of 88, score 0.55 |
| Round 2 warm-up 2 (93 fights) | ait_r2a | 26th of 95, score 0.59 (leaders 0.67, 10th 0.63), 0 errors |
| Round 2 warm-up 3 (92 fights, 19:00 UTC 11-24) | ait_r2f | 9th of 95 by rating (1546; was 1193), score 0.68 = 4th best score (leader 0.76, 2nd 0.71, 3rd 0.70), 60 W / 6 D / 26 L, 0 errors and 0 warnings in 1,319 runs |

Our 12 saved fights of warm-up 3 against the 14 of warm-up 2 (`tools/ait/night_fights.py 8 2 3`): 9 W / 3 L (was 6 W / 2 D / 6 L), no cut,
damage taken per fight 1,062 (was 1,889), our leek died in 41% (64%), kills 1.58 (0.86), damage dealt 2,503 (2,358);
operations per turn median 1.79M, max 5.13M (1.25M / 2.61M). Vampirization was not cast once (2.3 wasted casts a fight
before); air swings 6 a fight on the fighter, 13-17 on tank and summoner; the fighter's thorn covers an ally in 36% of casts.

Official night of round 2: 05:00 UTC 11-25, on this same file.

## What worked (server rig, 16 fights each unless noted, against the then-live file)

| Change | Result | What it does |
|---|---|---|
| Summoner fix (r2a) | 24 of 24 locally; real night: 2.5 summons, 2,042 damage on that build (was 0 and 482) | fire bulb summoned and buffed |
| Air swings (r2e) | 13 of 16; local 19-5 | leftover TP swings the broadsword / sword at an empty cell: its buff lands on the caster whatever it hits |
| Exact replies (x2) | 14 of 16 | the 2 most threatening non-focus enemies on each end cell get the full reply search instead of a range guess; damage taken per turn 82 vs 123 |
| Chip aim (v1) | 10 of 14 | area support chips aimed where they catch allies / multiplied targets; vampirization no longer cast for nothing |
| Exact replies + chip aim (r2f) | 11 of 14 (11 of 13 at upload) | whole-turn operations up to 86% of the leek's budget, 0 cuts, 0 errors |

## What did not work (or is not proven)

| Change | Result |
|---|---|
| Budget 50% -> 85% alone | 6 W / 9 L / 1 D |
| Every reachable end cell for the best plans | 12-12 locally |
| Full search on other attackable enemies (gain rule) | 11-13 locally |
| Same, only to finish kills | 9 of 16; triggered 6 times in 543 turns |
| Measured hit rates + next-turn strike map | 5 of 16; local 10-18 |
| Ally healing with spare TP | 8 of 16; local 13-11 |
| Blast awareness (allies / extra enemies in the area) | 8 of 16, although ally damage per bazooka shot fell 16 -> 7 and double hits rose 13% -> 26% |
| Three exact enemies instead of two (x3) | 8 of 11 + 1 draw: not better than two (14 of 16) |
| Blast awareness on top of the live r2f (xva / xvb / xvc) | 22 of 39 (10 of 16 + 3 of 7 on 11-24 afternoon, then 9 of 16 at 18:20 UTC; one-sided p 0.26): not proven; file `V10/ab/ait_xva.py`, not uploaded |

Lesson: more candidates ranked by the same scores change nothing, and making the leek bolder loses even when its
damage prediction becomes accurate. What paid was making facts exact (who can really hit a cell, what a chip really
does) while keeping the cautious stance.

## Measurements worth keeping (28 real 8 v 8 fights of round 2)

- We predicted 259 damage on us per turn and took 85; 58% of it came from enemies other than the focus.
- A leek hits a given opponent on 55 / 42 / 28 / 15 / 2% of its turns at 1-4 / 5-8 / 9-12 / 13-17 / 18+ cells when that
  opponent is its nearest; x0.65 / 0.45 / 0.25 for its 2nd / 3rd / 4th+ nearest; twice as often under 40% life.
- Top-10 farmers' leeks vs ours: damage dealt equal (2,277 vs 2,226); they take less (1,335 vs 1,652), kill more
  (1.24 vs 0.82), heal allies (164 vs 0) and hit their own allies less (59 vs 181 damage a fight).
- Our vampirization healed 0 in 35 casts: its heal is multiplied by the enemies in its area, the caster not counted.
- Round 1 (1 v 1): we used 0.14M of 11M operations on a median turn; in losses to top-30 entries their bulbs dealt
  688 a fight against our 210.

## Tools (all in the repo, untracked)

- `tools/kit_audit.py <round id>`: per item, how the planner classes it, how often it is used in local team fights and
  what each use produced; lists items never used, used with no effect, and items that hit allies.
- `tools/ait/mk_*.py`: patch builders (wide, air, exact, chip, aoe, two, team); `build_r2f.sh` chains the live ones;
  `build_from_src.py <out> NAME=value ...` builds `V10/src` with switches overridden.
- `tools/ait/up.py <file> <tag>` + `chain_srv.sh <tag>`: scratch upload and 8 v 8 server rig, both sides;
  `tally.py`, `beh.py`, `chipuse.py` read the results. `team_ab.py`: local team fights (also `equiv` mode).
- `tools/ait/fetch_night.py <round> <night>` then `night_fights.py <round> <night> ...`: ranking, and what our leek did in our saved fights of a night.
- `tools/kit_audit.py --leek all`: the same audit on the four ladder leeks' real solo fights (report of 11-24: `data/ait/logs/ladder_audit.log`).
- `data/ait/`: templates, rankings, our saved real fights of both rounds.

## Test method and its limits

- The server rig has a side bias (team 2 won 17 of 24 mirror fights): always run both sides.
- Both rigs are our AI against itself. Mechanical gains have carried over to real nights; changes of attitude may not.
- Local team fights reach 4+ GB per process: two at a time, started detached. Local operation counts are not the server's.
- Local runs under-rate the operation-heavy variants: locally both sides get 90% of the budget and a 3 s CPU-clock
  stop that the server does not have. Exact replies was 13-11 locally and 14 of 16 on the server; exact + chip + blast
  9-14-1 locally and 7 of 8 on the server. Judge budget-heavy changes on the server rig only.
- A live upload in the middle of a chain changes what the candidate fights: `tools/ait/tally_split.py <cutoff> <tags>`
  splits a chain's fights by start time.
- A killed rig leaves 16 test leeks (`a0x`..`b3y`) on the account: delete them.

## Open

- Exact replies also apply to the ladder's team fights (farmer / team): not tested there, nothing deployed.
- The reply model still assumes a damaged enemy casts its heal chips first (ladder fight 54907753): not measured, no fix.
- Never used in the round 2 kit: jump, loam, mutation, crushing, devil strike. Single-target buffs are never given to allies.
- Round 3 (free-for-all of 10) template was not published; run the audit on it first.
