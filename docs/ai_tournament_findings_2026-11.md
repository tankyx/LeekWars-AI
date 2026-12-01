# AI tournament findings, 2026-11-23 / 25 (week 1, rounds 1 to 3)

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
| **Round 2 official** (362 fights, 05:00 UTC 11-25) | ait_r2f | **30th of 98** by rating (1243), score 0.555 = 25th best score (leader 0.69, 10th 0.61, 20th 0.57), 190 W / 22 D / 150 L, 0 errors and 0 warnings in 6,194 runs |

Our 12 saved fights of warm-up 3 against the 14 of warm-up 2 (`tools/ait/night_fights.py 8 2 3`): 9 W / 3 L (was 6 W / 2 D / 6 L), no cut,
damage taken per fight 1,062 (was 1,889), our leek died in 41% (64%), kills 1.58 (0.86), damage dealt 2,503 (2,358);
operations per turn median 1.79M, max 5.13M (1.25M / 2.61M). Vampirization was not cast once (2.3 wasted casts a fight
before); air swings 6 a fight on the fighter, 13-17 on tank and summoner; the fighter's thorn covers an ally in 36% of casts.

Official night of round 2 (05:00 UTC 11-25, same file): the warm-up 3 jump did NOT hold. Over our 25 saved fights
(14 W / 1 D / 10 L, no cut): damage taken per fight 1,869 and our leek died in 64% - the figures of warm-up 2 on the old
build - with kills 1.28 and damage dealt 2,501. Warm-up 3 was 92 fights with 7 random teammates each (score +-0.05) and
only 12 saved fights; the official night's 362 fights are the reliable measure. So on real nights r2f (30th of 98,
0.555) is not measurably better than r2a (26th of 95, 0.59): the server-rig wins of the r2e / r2f features (13-14 of
16 against our own previous build) did not show up against the real field.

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
- Both rigs are our AI against itself. The summoner fix carried over to real nights (0 -> 2.5 summons); the r2e / r2f
  gains (13-14 of 16 in the rig) did not move the official rank. A rig win against our own build is not evidence of a gain on the field.
- Local team fights reach 4+ GB per process: two at a time, started detached. Local operation counts are not the server's.
- Local runs under-rate the operation-heavy variants: locally both sides get 90% of the budget and a 3 s CPU-clock
  stop that the server does not have. Exact replies was 13-11 locally and 14 of 16 on the server; exact + chip + blast
  9-14-1 locally and 7 of 8 on the server. Judge budget-heavy changes on the server rig only.
- A live upload in the middle of a chain changes what the candidate fights: `tools/ait/tally_split.py <cutoff> <tags>`
  splits a chain's fights by start time.
- A killed rig leaves 16 test leeks (`a0x`..`b3y`) on the account: delete them.

## Round 3: free-for-all of 10 (2026-11-25)

One build for everyone: level 283, life 1870, STR 294, WIS 170, RES 120, TP 18, MP 5, 7 cores (7M operations a turn);
enhanced lightninger, b_laser, rifle, sword; therapy, elevation, teleportation, steroid, fortress, knowledge, meteorite,
lightning, remission, inversion, armor, solidification. Nights: warm-ups 09:00 / 14:00 / 19:00 UTC 11-25, official
05:00 UTC 11-26. Engine rules (public generator): one team per leek, random start cells, +2 power to every living entity
each turn, +10 power and half of the victim's to a killer.

**The score is the mean place**, (10 - place) / 9 per fight: tagadanar 36 wins of 50 = 0.93, Matux 6 wins = 0.78. Two
leeks alive at turn 64 = a "draw" (place 1.5). Surviving longer counts, not only winning.

**Warm-up 1 (live file = ait_r2f, 101 entries, 50 fights): 52nd, 2 W / 1 D / 47 L, score 0.514**, 1 error in 580 runs
(not in a saved fight). With 10 official test fights on the same file: 23 real fights, mean place 4.98; the other
active entries average 4.88, the 20% of leeks that never deal damage 7.87. We die by turn 4 in 6 of the 23.

What the real fights showed (`tools/ait/br_night.py files data/ait/r3n1 data/ait/r3test`):

| Finding | Us | Leeks placed 1 / 1-3 |
|---|---|---|
| b_laser casts per 10 turns alive | 4.0 | 0.7 |
| What a b_laser shot does (all casts) | deals 251 and **heals its target 155** | |
| Enhanced lightninger casts per 10 turns | 4.4 (3.2 on the night) | 4.6-5.3; each gives its caster a flat 107 |
| Life gained from elevation | 225 (knowledge on: 4%) | 379 (knowledge on: 78%, up to 431) |
| First turn | elevation, then an attack | solidification > armor > fortress, knowledge > elevation > fortress |
| Leaves scored on turn 1 (server logs) | 6-15 | |
| Kills per fight / damage taken per turn | 1.0 / 266 | 4.1 / 185 |

- **b_laser:** its heal effect lands on whatever the beam hits. Our simulator gave every heal effect to the caster, so
  the b_laser looked like the best item of the kit while the lightninger's flat self-heal (effect 57) was not simulated.
- **Turn 1:** with 8 other leeks, snapshots take 0.15M operations, plan generation and simulation 1.3M and the first
  leaves 0.5M of cache building; the cold-turn stop at 30% of the budget (2.1M) leaves 6-15 scored leaves, so turn 1
  plays the first attack in the list even with its own death predicted (V 0.03 in fight 54924545).
- **Elevation:** the planner put it in front of every turn-1 plan and listed self chips in kit / cost order, so it was
  cast before knowledge (+250 wisdom doubles it) and fortress / armor before solidification.

**Candidate `V10/ab/ait_r3x.py`** (`tools/ait/build_r3.sh`, patch builders on ait_r2f):
`mk_r3.py` (a heal that lands on the target heals the target; flat heal on the caster; such items out of the leftover
attacks) -> `COLD_FRAC` 0.30 -> 0.60 -> `mk_ffa.py` (while n > 1 enemy leeks live and we have no ally: leaf value =
1/n x the duel value + (1 - 1/n) x our own state against the focus put back at full life; the terms that push to fight
divided by n; a kill = 0.15 + 1/n + our own state on the end cell after the others' replies, instead of a flat 1.1)
-> `mk_tgt.py` (focus = weakest enemy in reach) -> `mk_self.py` (wisdom buff before vitality / heals, resistance buff
before shields, themed self plans, no forced elevation on turn 1 when a wisdom buff is ready). In a duel the file plays
exactly like ait_r2f without the kit fixes (identical action logs on 2 of 2 local fights for the free-for-all part).

Server free-for-all rig (`tools/ait/srv_br.py`, real engine, 10 test leeks, files mixed in one fight; mean place, lower
is better; final figures, logs in `data/ait/logs/br_s*.log`, fights in `data/ait/br_srv/`):

| Test | Fights | Mean place |
|---|---|---|
| live ait_r2f vs kit fixes (5 : 5) | 10 (+ 11 local) | 6.38 vs **4.62** (local 5.99 vs 5.01) |
| kit fixes: turn-1 budget 30% vs 60% (5 : 5) | 30 | 5.53 vs 5.47; 0 cuts in 300 first turns at 4.2M operations |
| on kit fixes + 60%: base / target choice / free-for-all scoring / both (3 : 2 : 3 : 2) | 24 (+ 18 local) | 6.22 / 6.52 / **4.71** / 4.58 (local 5.99 / 5.58 / 4.97 / 5.47) |
| on kit fixes + 60%: self-chip order off vs on (5 : 5) | 30 | 5.99 vs **5.01** |
| live ait_r2f : everything but self order : candidate (3 : 3 : 4) | 40 | 7.90 : 5.74 : **3.52** (top 3: 5% / 21% / 56%; wins 1% / 5% / 19%) |
| 2 idle leeks : live ait_r2f : candidate : candidate without target choice (2 : 3 : 3 : 2) | 30 | 8.68 : 6.91 : **3.34** : 3.43 (wins 0 / 2% / 22% / 13%; kills 0 / 0.40 / 1.87 / 1.10) |

Target choice alone shows no gain in mean place in any rig (3.34 vs 3.43 with two idle leeks in the fight), but more
kills and wins there (1.87 vs 1.10 kills, 22% vs 13% wins over 90 / 60 leek-fights): it stays in the candidate.
All of this is our AI against itself. The kit fixes are facts measured on real fights (the class of change that
carried over in round 2: the summoner fix); the free-for-all scoring is an attitude change and only real fights can
confirm it: after an upload, the official test fights (`tools/ait/br_test.py 9 <n>`, 50 a day, 40 left on 11-25) and the
next warm-up measure it against the field (baseline: mean place 4.98 over 23 fights, 0.514 over the 50 of warm-up 1).

**Uploaded 11:27 UTC 11-25** (owner's word) on `10.0/V10/v10_ait.py`: 221,535 characters minified, identical to the file
the rig tested; rollback copy `data/ait/v10_ait_before_r3.min.py`. Field check, 20 official test fights against real
entries (`data/ait/r3test_x/`): **mean place 2.25** (score 0.861), 6 wins, places 1 to 4 only, 0 errors, 0 cut turns, 0
fallbacks, turn operations max 6.0M (first turn max 4.2M). The old file in the same kind of test: 4.70 over 10 fights.
Per turn alive we deal 318 and take 267 (others 292 / 304), 2.2 kills a fight (others 0.76), death turn 19.6 (8.9).

### Kills, power and reach in a free-for-all (20 official tests of the candidate, 2026-11-25)

Engine rule (`State.java`): every living entity gains 2 power a turn, and a killer takes +10 power and half of the
victim's power, for the rest of the fight (power multiplies every damage dealt). In our 20 test fights:

- we entered 11 final duels: with more power than the other leek at its start 8 times (6 won; the 2 lost: one
  entered at 984 life against 2280, one lost over 26 turns to a kiting leek), with less power 3 times (0 won:
  26 v 111, 46 v 184, 64 v 182). In the 9 fights where we died earlier, the leek that landed the last hit held more
  power than us in only 3 - several leeks hit us, so the killer's power explains nothing there (a first count
  that said "2 to 4 times our power" read their power at the end of the fight, our kill included: wrong);
- kills: 2.2 a fight for us, 3.85 for the winners. Other leeks took 111 kills while we were alive, 70 of them on
  turns 1-6. Of the 54 victims under 800 life at our turn before, about half stood beyond walking reach (15 cells)
  but within teleport reach (16-27 cells); under 400 life: 6% in walking reach, 76% in teleport reach;
- mid and late game (2-4 enemies left) we often have no attack at all: focus at 7-8 cells without line of sight,
  "attacking plans evaluated=0", shields recast and a sword swung in the air.

How the leeks placed 1st use the two chips we ignored (43 real fights, `tools/ait/br_tele.py`):

| Chip | Casts | Turn | Enemies alive | Their life | Nearest enemy before -> end of turn | Damage after it | Kill that turn |
|---|---|---|---|---|---|---|---|
| teleportation | 37 | 14.9 | 3.4 | 2029 | 11.7 -> 8.5 | 528 | 27% |
| inversion | 15 | 14.2 | 3.9 | 1968 | 4.9 -> 8.6 | 879 (842 on the swapped target) | 33% (target dead by their next turn: 50%) |

Teleportation is their reach: full life, target out of range, teleport, shoot, often for the kill. Inversion (4 TP:
swap + 20% vulnerability for one turn) opens a burst on a target at about 5 cells. Leeks placed 4th or worse cast
both early (turn 5-6, 6-7 enemies alive) with half the damage.

### Warm-up 2 of round 3 on ait_r3x (2026-11-25 14:00 UTC, 105 entries, 50 fights)

10th in the site ranking (rating 1421; 52nd / 999 after warm-up 1). The night's own score: **0.804 = mean place
2.76**, 11th of 105 by score, 24 wins / 8 draws / 18 losses (4th most wins; a draw = two leeks alive at turn 64).
Top of the night: mikafouenski 0.924, EstebanC3 0.873, then nine entries between 0.831 and 0.804. With the 20
official tests (2.25) that is 2.61 over 70 real fights; the old file: 4.98 over 23. Our 23 saved fights: mean place
2.70, 2.48 kills, 0 errors, 0 cut turns; 4 of them ended 5th to 10th (dead on turns 3, 6, 7, 15: two or three strong
leeks on us from the first turns, replies predicted at a quarter to a half of what landed, no way out) - about 0.7
place of the average; 4 draws (in one we took 0 damage and could not reach the last leek).

### Kills, teleportation and inversion: `tools/ait/mk_hunt.py` -> `V10/ab/ait_r3g.py` (2026-11-25, not uploaded at 14:00 UTC)

Owner: "Add teleportation and inversion. Also, killing a leek during a BR gives us a buff for the rest of the fight".
On top of the live candidate (ait_r3x):

- **Kill value** = (10 + victim's power / 2) / (100 + our power): the share of our damage multiplier the kill adds
  (0.11 on turn 2, 0.2-0.5 later), instead of a flat 0.15; a kill on a cell where the others then kill us stays at 0.15.
- **Teleport-then-shoot** (the JUMP_REACH plans, with the landing cell in the plan signature and their own end
  cells: the 2 least threatened, the 2 farthest, the 2 nearest hidden within the MP left).
- **Far kill target**: teleportation ready and an enemy beyond walking reach that one teleport + one item kills -
  it becomes the turn's focus (the one holding the most power), unless the focus in reach is itself a kill.
- **Flee**: only when our life minus what they can deal on our cell is under 35% of our max life - heal / shield chips,
  then teleport to the cell farthest from every enemy.
- **Inversion** as an attack opener: swap simulated (we end on the target's cell, the other leeks' threat is read
  there, the target's reply is mirrored), 20% vulnerability on the target for the rest of the turn.
- **Gate (HUNT_N = 3)**: with more than 3 enemies alive, teleport-then-shoot and inversion plans are kept only when
  they kill. Without it (`ait_r3h.py`): teleport + one sword hit on turn 3, inversion every 4 turns as a damage
  filler (55 casts in 3 fights, no kill), 5.2 / 5.65 mean place against 5.8 / 5.35 for the live file over 7 fights.

Server rig, mean place (lower is better), all fights without an AI error:

| Fight mix | Fights | Live ait_r3x | ait_r3g |
|---|---|---|---|
| live 5 : r3g 5 | 30 | 5.70 (wins 8%, top 3 25%, kills 0.65) | **5.30** (wins 12%, top 3 35%, kills 1.15) |
| 2 idle : 2 ait_r2f : 3 live : 3 r3g | 30 | 3.92 (wins 17%, top 3 46%, kills 1.22) | **3.58** (wins 17%, top 3 52%, kills 1.64) |

About 0.35-0.4 place in both mixes (240 leek-fights an arm; together about 1.5 standard errors: a lean, not a
proof); kills clearly up. Chip use of r3g in those 60 fights: teleportation 211 casts (about 1 a leek-fight), a kill
that turn on 35%; inversion 68 casts, 789 damage after it, a kill on 29% - the winners' figures above are 27% and 33%.
Kill value x2 (`ait_r3g2.py`) against x1 in the weak-field mix: 3.71 against 3.93 after 23 fights, no difference
shown (final, 30 fights: 3.69 against 3.96). Multi-target on idle turns (`ait_r3m.py`): 3.77 against 3.56 for r3g
after 19 fights, no gain.

**Uploaded 14:51 UTC 11-25** (owner: "Upload the tournament version and test it"): `10.0/V10/v10_ait.py` = minified
`ait_r3g.py` (229,088 characters, copy `data/ait/v10_ait_r3g.min.py`; the previous version: `v10_ait_r3x.min.py`).
The last 20 official tests of the day, real entries (`data/ait/r3test_g/`):

| Version | Fights | Mean place | Wins | 2nd-3rd | 4th | 5th or worse | Kills a fight |
|---|---|---|---|---|---|---|---|
| ait_r3x, official tests | 20 | 2.25 | 6 | 12 | 2 | 0 | 2.20 |
| ait_r3x, warm-up 2 (whole night) | 50 | 2.76 | 24 (+ 8 draws) | | | | 2.23 |
| ait_r3x, both | 70 | 2.61 | 30 (43%) | | | | |
| **ait_r3g, official tests** | 20 | **2.60** | **10 (50%)** | 6 | 1 | 3 | 3.05 |

No error, no cut turn, no fallback; turn operations max 6.0M. Teleportation: 16 casts, a kill that turn on 8;
inversion: 21 casts, 733 damage after it, a kill on 5; the far kill target chosen 12 times. Reading: the same mean
place as the previous version over its 70 fights, with second and third places turned into wins and three bad fights
(10th: three leeks on us before our first turn, dead on turn 2; 8th: dead on turn 5 after three turns of healing;
5th: a teleport kill on turn 4 with 8 enemies alive, then hit every turn). Early deaths are the open problem of both
versions: every enemy in range counts as hitting us at 60% (`others_threat`), so no cell looks safer than another
in a crowd and the flee plans do not win; real entries aim at their nearest enemy on about 80% of their casts.

Tools of the day: `br_ab.py` (local free-for-all rig; the local generator's `Scenario.java` now reads `type` /
`context`), `srv_br.py` (server rig), `br_test.py` (official tests), `br_night.py` (reader for real or rig fights),
`mk_r3.py` / `mk_ffa.py` / `mk_tgt.py` / `mk_self.py`, `build_r3.sh`, `mk_hunt.py` (kills, teleportation, inversion),
`br_tele.py` (every teleportation / inversion cast in saved fights).

## Round 6: 1 v 1, level 10 (2026-11-29)

Kit: 207 life, STR 12, WIS 28, RES 10, TP 11, MP 4; machine gun (4 TP, 3 hits 10-15), pistol, ice, pebble (2-34),
shock, bandage, protein (raw STR +80-100 for 2 turns, cooldown 3), helmet (absolute shield 15 for 2 turns, cooldown 3).

| Night | File | Place | W-D-L | Score |
|---|---|---|---|---|
| warm-up 3 | ait_r5g2 | 34 / 129 | 48-17-35 | 0.565 |
| official | ait_r6k (draw fix: fire pull, inert enemy) | 43 / 131 | 112-12-76 | 0.59 |

The draw fix worked (draws 17% -> 6%). Losses grew in 9-20 turn fights. By the opponent's place that night: top 10
1-0-4, 11-30 3-3-14, 31-60 54-8-54, 61+ 54-1-4. Autopsy of the 203 official fights (data/ait/r6n4/f):

- Damage per attack TP vs the top 60: theirs 9.3, ours 5.7-6.2. They spent 71% of their attack TP under protein
  (ours 50%) and attacked our helmet unbuffed 117 times (we attacked theirs ~400 times). Ice or pistol into a helmet
  without protein: 0.8-0.9 damage per TP; machine gun on a bare target with protein: 17.
- In the 54 losses vs places 31-60 they healed 91 a fight, we healed 29.
- Engine timing (actions 302 / 303): an effect cast on turn n is removed at the start of its holder's turn n + 2, so a
  helmet covers two enemy turns.
- Planner (local diagnostic, V10/ab/ait_r6qd.py logs V10H): the helmet went out every time it was ready, also on turns
  with a predicted reply of 0, and was on cooldown when the burst came (predicted reply 154, no helmet). On the server
  only 17 of 524 turns with a predicted reply >= 60 carried a helmet. The self-cast openers never combined a shield
  with a heal or a buff, and the shield group came last under the ops cut.
- Already written for level 300 and off: SHIELD_HOLD (shield only where a reply is predicted) and BUFF_SYNC (damage
  buffs only on a strike turn or as prep within reach).

Test pool (tools/ait/pool.py): six kit-agnostic style bots (V10/ab/pool_bot.py) plus clones of real opponents
(`tools/ait/clone_prof.py` -> STYLE='clone': heal threshold, when it shields, protein timing, fires into a shield
or not, range, kite, item mix). r6k vs 16 clones: 0.76 (real 0.39 vs the same farmers), Pearson 0.62, Spearman 0.69
per opponent. The clones are too easy (7-turn fights vs 18 real). Single runs of 8 fights per opponent swing by
+-0.2: compare versions in interleaved rounds only.

Not adopted: life-race leaf (mk_race.py, non-transitive), exchange rollout leaf (mk_roll.py: clones 0.66 vs 0.76,
costs plans under the ops cap: 52 -> 29 a turn).

Interleaved A/B (3 rounds, turtle + 9 clones, 4 fights a side a round, 240 fights an arm):

| Arm | Score | Rounds | Turtle |
|---|---|---|---|
| r6k (live) | 0.604 +-0.032 | 0.61 / 0.56 / 0.64 | 0.46 |
| r6kx = r6k + SHIELD_HOLD + BUFF_SYNC | **0.650** +-0.031 | 0.66 / 0.64 / 0.65 | 0.54 |
| r6q = r6k + all openers, cell-first loop (mk_pre.py) | 0.521 | 0.55 / 0.51 / 0.50 | 0.12 |
| r6qx = r6q + both switches | 0.525 | 0.59 / 0.50 / 0.49 | 0.38 |

r6kx check (8 a side): bots 0.89 (idle 16/16 in 8 turns, turtle 10-6), 0 errors; vs r6k 8-8, r5g2 8-8, r6j 6-10.
The extra openers hurt; the two level-300 switches help on this kit. Not uploaded (no round open).

### Opponent model (V11 OPP_MODEL, 2026-11-29, not adopted)

Reply-model error on 432 pool fights (r6kx / V11, 2,437 enemy turns; predicted = our `V10 ... reply=` line, actual =
the damage taken in the enemy turn that followed): actual / predicted 0.80. The gap sits on the turns the enemy spends
TP on itself: shield + buff + heal + attack, predicted 69, taken 30 (161 turns); shield + heal + attack 78 vs 52 (144).
The reply's enemy never casts its own shield, and our next turn is planned against an enemy without that helmet.

OPP_MODEL (60_search.py, off by default): per enemy, from its chip cooldowns at each of our turns (cast = cooldown
back at its base, chance = cooldown <= 1 at the end of our previous turn; checked against the action log, exact), the
share of chances on which it casts each self shield (binned: within our walk + range or not), heal (chance = missing
more than half the heal) and damage buff. After OPP_MIN 2 chances: a shield cast >= OPP_ON 0.6 goes up first in its
reply (TP and shield on its side); a heal / buff cast <= OPP_OFF 0.25 leaves the reply and the heal capacity. Log line
`V11O T<n> habits <item>[n|f]:<casts>/<chances>`. det PASS with the switch off (solo_main 12/12, ait_r5 1/1).

Interleaved A/B, same build, RIG_AIT copies v10_chk_v11t (off) / v10_chk_v11o (on), 3 rounds x turtle + 9 clones:

| Arm | W-D-L | Score | actual / predicted reply | turns off by > 40 HP (over / under) |
|---|---|---|---|---|
| off (v11t) | 153-0-87 | **0.637** | 0.83 | 155 / 70 of 1,390 |
| on (v11o) | 150-0-90 | 0.625 | 0.94 | 126 / 93 of 1,389 |

The prediction is better calibrated, the result does not move (diff -0.012, SE ~0.045; per clone both ways). New
miss: buff + heal + attack turns now under-predicted (37 vs 57): the forced shield takes TP the enemy spent on protein
(helmet and protein share cooldown 3, it alternates). Reading: on this kit the reply's accuracy is not what loses
fights; the autopsy gaps are our own play (9.3 vs 5.7-6.2 damage per attack TP, heals 91 vs 29 a fight).

### Heal credit (V11 HEAL_W, 2026-11-29, adopted in ait_small, live)

Our heals on the same 240 control fights (v11t), by life missing at the start of the turn, bandage cast rate:

| Missing | Our turns | We cast | Enemy turns | Enemy casts |
|---|---|---|---|---|
| < 33 | 1,224 | 0.01 | 898 | 0.00 |
| 33-80 | 249 | 0.22 | 244 | 0.60 |
| 80-140 | 162 | 0.15 | 296 | 0.95 |
| 140+ | 149 | 0.15 | 320 | 1.00 |

Healed per fight: us 19, enemies 106. Bandage = 2 TP for ~33 HP (wisdom 28), ~16 HP per TP; our attacks ~6 damage per
TP. In score_end, damage dealt gets `k_aggr x dealt / their max` on top of the leaf; a heal had only the leaf, and the
level-300 value net barely sees life at level 10. `HEAL_W` (default 0) adds `k_aggr x HEAL_W x healed / our max`.
A/B v11t (0) vs v11h (1.0), same protocol as above (`data/ait/pool/ab7_*.txt`, 240 fights an arm): v11h 0.675
(162-0-78, rounds 0.662 / 0.713 / 0.650) vs v11t 0.646 (155-0-85, 0.637 / 0.688 / 0.613), ahead in every round. Heals
per fight 19 -> 37; bandage at 80+ missing 15% -> ~33%. `HEAL_W: 1.0` is in `ait_small` and live on v11.py since
2026-11-29 (build 6eeda110; ladder det replay identical, solo_main 12/12).

## Round 13: 1 v 1, level 206 (template `data/ait/get_13.json`, night 1 on 2026-11-30 09:00 UTC)

Life 3038, 18 TP, 7 MP, STR 224 / MAG 262 / WIS 238 / RES 307 / SCI 40; fortress, shield, solidification,
ball_and_chain, boxing_glove, serum, toxin, wizardry, tranquilizer, crushing; weapons 109 / 46 / 184 / 277. V11 detects
`ait+ait_duel` (43 switches); `ait_small` does not apply (level >= 100).

Baseline, live build v11u, 4 fights a side: idle / rusher / sniper / kiter 1.00, buffer 0.94, turtle 0.62, r6base
0.81; bots mean 0.927 (53-2-9). Turn 1 casts solidification + shield + fortress at distance 11 with a predicted reply
of 0, so shields expire before contact.

| A/B (3 rounds x 7 opponents x 4 a side, 168 fights an arm) | Variant | Live (v11u) | Head to head (8 a side) |
|---|---|---|---|
| `SHIELD_HOLD` on (no shield when the predicted reply is 0) | 0.848 (141-3-24) | 0.848 (138-9-21) | 2-1-13, 0.16 |
| Ladder profile (`FORCE_PROFILE='main'`) | 0.818 (136-3-29) | 0.848 (140-5-23) | 7-1-8, 0.47 |

- `SHIELD_HOLD`: tied on the pool (better vs turtle 0.75 vs 0.58, worse vs r6base 0.38 vs 0.60) but lost the head to
  head badly. Not adopted.
- Ladder profile: behind in all three rounds (0.848 / 0.821 / 0.786 vs 0.866 / 0.857 / 0.821), even head to head
  (the baseline's 5-3 for the ladder profile was noise). The tournament profile stays.
- No own errors or cuts in either arm; all cuts logged were the opponent's.

### Kit change on 2026-11-30 (25 chips): watchdog cuts, `ait_duel` WARM_FRAC 0.30 (live 08:42 UTC)

The round 13 template was changed before night 1: 25 chips instead of 10 (crushing out; punishment, armoring, armor,
wall, meteorite, teleportation, prism, knowledge, grapple, inversion, antidote, soporific, winged boots, chilli
pepper, remission, adrenaline in). Saved as `data/ait/get_13b.json` (the old kit stays in `get_13.json`); the tables
above are on the old kit.

With 25 chips every warm turn ran to the `ait` stop (WARM_FRAC 0.85 = 10.2M ops at level 206) and long fights hit the
server watchdog: one cut and the AI is off for the rest of the fight.

| `ait_duel` WARM_FRAC | Fights with our cut | buffer | turtle | rusher / kiter | Head to head |
|---|---|---|---|---|---|
| 0.85 (live before) | 13 / 14 | 0-8-0 | 0-2-4 (6) | 8-0 / 7-1 | |
| 0.50 (6.0M) | 2 / 16 | 0-8-0 | 0-7-1 | | |
| 0.30 (3.6M) | 0 / 40 | 0-8-0 | 0-7-1 | 8-0 / 8-0 | 4-0-4 vs 0.50 |

0.30 uploaded (owner "Automatically upload"): build f048fa77, `data/ait/port/v11_live_20261130_wf30.min.py`; det PASS
solo_main 12/12 and ait_r5 1/1. The verify reference for ait_r5 must be `V10/ab/ait_r5c.py`: the harness forces the
profile on the candidate only, so a V11 reference plays the ladder profile.

Still open: buffer and turtle are 64-turn draws on the new kit; the bots out-heal our damage (buffer heals ~15,000 a
fight with remission, armoring and serum).

## Open

- Exact replies also apply to the ladder's team fights (farmer / team): not tested there, nothing deployed.
- The reply model still assumes a damaged enemy casts its heal chips first (ladder fight 54907753): not measured, no fix.
- Never used in the round 2 kit: jump, loam, mutation, crushing, devil strike. Single-target buffs are never given to allies.
- Round 3: the candidate is not uploaded (owner's word); see the section above.

### Round 13 night 1 (warmup 1): result, field, pepper, the night-2 respec

Night 1 ran entirely on the pre-respec build (life 3038, STR 224, MAG 262, RES 307), 100 fights a farmer.
Official: **79 / 138, 37-25-38, score 0.495** (chabrogar 0.72, Rata6 0.745, Raquil 0.73 at the top; they draw 51-61
of 100 and lose at most 9). Crawled 6,974 fights (`results_13_1_all.json`, `myfights_13_1.json`).

Field, per side (our 100 fights vs the top 10):

| | us | top 10 | top 10 vs kiters | us vs kiters |
|---|---|---|---|---|
| fights | 100 | 2,061 sides | 432 | 23 |
| W-D-L | 37-25-38 | 807-1123-131 | 159-235-38 | 5-0-18 |
| turns | 32 | 46 | 50 | 19 |
| damage / turn | 183 (poison 70) | 223 (151) | 270 (197) | 187 (75) |
| heal / turn | 61 | 140 | 179 | 88 |
| TP: mel / rng / poison | 4.6 / 2.8 / 0.3 | 1.0 / 3.7 / 1.3 | 0.5 / 4.7 / 1.7 | 1.7 / 4.6 / 0.2 |
| TP: heal / buff / shield / summon | 0.8 / 3.0 / 2.6 / 0.0 | 2.6 / 2.2 / 3.0 / 0.5 | 2.8 / 2.0 / 2.4 / 0.4 | 1.1 / 3.3 / 3.0 / 0.0 |
| shot distance | 2.7 | 4.9 | 5.5 | 4.7 |

- 38 of 138 farmers kite in most of their fights; 9 of the top 10 do. The top 10 do not beat kiters: they draw 235 of
  432. We lose 18 of 23 (in 19 turns, out-damaged 247 to 187, out-poisoned 143 to 75) — the gap is that we lose where
  they draw.
- We shoot from 2.7 cells on average (axe 4.3 TP a turn, the top 10 use the flame thrower at 4.9-5.5 and 3.4 TP), we
  heal 0.8 TP a turn against 2.8, and we never summon (pepper 1.8 a fight for the top 10).
- The 25 draws are 64-turn stalemates against healer bots: they heal 138 a turn, we 53. The top 10 draw these too.
- 3 of the 100 fights logged one `1002` error of ours (90 came from the opponents); **2 were watchdog cuts**:
  55106512 (turn 39, then 25 idle turns, a draw) and 55103781 (turn 63, idle on the last turn, a draw). The third,
  55104475 (turn 21), was not a cut: the AI kept acting (42 actions) and won.

Pepper: sides that cast one score **0.595 (n 2,707) against 0.469**, at equal strength and fight length, and strong
farmers cast it on turns 1-2. Our pepper AI is implemented (`PEPPER` / `PEP_TURNS` / `PEP_NEAR` + `pepper_ai`, see
above) and works on the server, but PEPPER stays off: old stats 54-1-9 vs the pool (0.906) and 11-5 vs the live
build, on the night-2 template 8-8 against it and 0.775 vs the pool's 0.812 (1 more loss, 1 more draw, 0 cuts).

Night-2 build (fetched 11:10 UTC, `get_13c.json`, state 2): life 3038 -> **2497**, STR 224 -> **389**, MAG 262 ->
**399**, RES 307 -> **203**, same 25 chips. Fights halve in length. The live build on it: 0 cuts, 0 errors,
25-15-0 = 0.812 vs the pool — rusher 8-0 (7.8 turns), kiter 8-0 (11.5), sniper 8-0 (12.8; it was 5-8 on the old
stats), buffer 1-7, turtle 0-8 (the 64-turn draws survive).

Rejected A/Bs (old build): `SELF_ANTIDOTE` + `ANTI_LAST` 3-13 in the mirror, neutral vs the bots; `POIS_K` 2.0 10-14
in the mirror, no gain against the healers.

### `ait_duel` HEAL_W 1.0 (uploaded 2026-11-30 12:28 UTC)

The night-1 diagnosis (0.8 heal TP a turn against 2.8, out-healed 121 to 61) is `HEAL_W`, the switch that credits our
own healing like the damage we deal (1.0 already validated on `ait_small` in round 6):

| on `get_13c` | pool (buffer/turtle/kiter/sniper) | mirror vs the live build | heal life / turn |
|---|---|---|---|
| live (HEAL_W 0) | 0.765 (25-15-0 with rusher) | — | 86 |
| HEAL_W 0.5 | 0.750 | 4-4 | |
| HEAL_W 1.0 | 0.750 | **15-9** (24 fights) | 154 |

Hard stats in the mirror arms: heal TP 0.57 -> 1.65 a turn, life healed 86 -> 154 a turn, shield TP 3.22 -> 2.19,
buff TP unchanged (3.1 -> 3.4), kiter and sniper stay 8-0, buffer and turtle stay 0-16-0 draws, 0 cuts, 0 errors.
Uploaded with `tools/equip_v11.py` (build 98677f09, `data/ait/port/v11_live_20261130_healw.min.py`, all 12 leeks
read-back OK); det verify PASS solo_main 12/12 and ait_r5 1/1 against the builds they replace.

### Poison vs direct damage: measured, not assumed (2026-11-30, night 2 eve)

The night-1 gap looked like "we melee, they poison", so the question was whether to bias the engine toward poison.
Two measurements settled it; nothing was uploaded for it.

**1. Mechanics (generator source, `EffectDamage` / `EffectPoison`).**
- direct: `(v1 + jet·v2)(1+STR/100)(1+power) − rel% − abs` — shieldable, reduced by resistance-cast shields.
- poison: `(v1 + jet·v2)(1+MAG/100)(1+power)`, applied at the **start of the victim's turn** with `removeLife`,
  i.e. **no shield term at all** (only INVINCIBLE zeroes it) and it kills before they can heal.
- Per TP on the night-2 build (STR 389 x4.89, MAG 399 x4.99): flame thrower 6 TP = 183 direct + 269 poison over 2
  ticks = ~75/TP; axe 6 TP = 323 direct = 54/TP; bazooka 11 TP = 557 = 51/TP; sword 45/TP; toxin 5 TP = 449 poison
  over 3 ticks = 90/TP. Their remission heal is ~242 a cast (WIS 238) = 48 HP/TP, so the bar to beat is 48/TP:
  the axe is at the bar (below it after one wall), the flame thrower is 1.55x it. Weapons have no use limit in this
  kit (a night-1 fight shows 13 flame shots), the market's `max_uses` does not apply to the tournament template.

**2. How much of the poison we cast actually lands** (`scratchpad/r13n1/poiscal*.py`, nominal from the 302 poison
casts and the poison weapons, realized from the 110 ticks):

| caster | fights | casts | nominal | landed | realized |
|---|---|---|---|---|---|
| top 10 | 1,024 | 40,013 | 10.2M | 8.6M | 84% |
| rank 11-30 / 31-60 / rest | 2,040 / 3,012 / 7,721 | 58,590 / 76,368 / 37,125 | 13.8M / 19.4M / 8.9M | | 85% / 83% / 86% |
| us, night 1 | 100 | 941 | 219k | 183k-200k | 91-100% |

So poison is not being wasted (8-9% of the *chip* value is lost to recasting a live poison, 0% to antidote: the
field's antidote casts almost never meet a live poison). The engine's credit (0.5 x `POIS_K` in `lasting`, 0.55 in
`quick_value`) is conservative against an 85% realization — but raising it does not win:

| `ait_duel` on `get_13c` | kiter | sniper | buffer | turtle | mean |
|---|---|---|---|---|---|
| HEAL_W 1.0 (live 98677f09) | 8-0 | 8-0 | 0-8 | 0-8 | 0.750 |
| + POIS_K 1.5 | 8-0 | 7-1 | 0-8 | 0-8 | 0.719 |

Reason: against the healers the fight is throughput-bound, not valuation-bound — poison 135 a tick against their 138
of healing a turn is a 1:1 wash (that is why buffer/turtle draw 64 turns while the top 10 also draw them 235 of 432
against kiters), and against the kiters we win anyway. The field's poison arrives as the *rider* on the flame
thrower fired from 5.5 cells; ours is a symptom of the range gap, not of the credit.

### Next lever: where the TP goes in a kiter fight (2026-11-30, before night 2)

With poison ruled out as the lever (above), the night-1 numbers were re-cut per turn and per matchup:

| our fights, night 1 | turns | turns with 0 damage | dmg/turn | TP/turn: buff / ctrl / shield / heal / poison / move |
|---|---|---|---|---|
| vs kiters (23) | 438 | 31% | 187 | 3.3 / 2.2 / 3.0 / 1.1 / 0.2 / 0.8 |
| vs the rest (77) | 2,697 | 30% | 183 | 3.0 / 1.9 / 2.5 / 0.8 / 0.3 / 0.7 |
| top 10 vs kiters (432) | | | 270 | 2.0 / 1.1 / 2.4 / 2.8 / 1.7 / 0.1 |

We are not idle (31% of turns deal nothing, the top 10 sit at 47% of turns in *all* fights): we simply spend 5.5 TP
a turn on self-buffs and denial where they spend 1.5, and that is exactly the damage gap — our flame thrower gets
1.7 TP a turn against their 3.0, and their whole edge (247 against our 187) is poison 143 against 75. 18 TP is a hard
budget: 3.3 buff + 3.0 shield + 2.2 ctrl + 1.1 heal leaves room for ~1.3 attacks a turn, theirs for ~2.

Two candidate switches, both already in V11 and both validated on the small kit, both valuation-only (no rule):

| `ait_duel` on `get_13c`, n=4 a side | kiter | sniper | buffer | turtle | mean |
|---|---|---|---|---|---|
| live 98677f09 (HEAL_W 1.0) | 8-0 | 8-0 | 0-8 | 0-8 | 0.750 (16-16-0) |
| + `BUFF_SYNC` (buff only in a plan that strikes now, or as prep inside our strike reach) | 8-0 | 8-0 | 0-8 | 0-8 | 0.750 (16-16-0) |

Identical, 0 cuts, 0 errors — and the local hard stat barely moves (buff TP 3.55 -> 3.18 in the kiter fights), because
the pool's scripted bots do not punish the buff turns the way real kiters do. `BUFF_SYNC` is held: neutral locally,
unmeasurable against the real matchups before the freeze, and night 2 is already carrying a bigger change (the respec
plus HEAL_W).

The loop from here: night 2 runs HEAL_W 1.0 (the one measured fix); its fights are re-cut with the same pipeline
(`mine.py`, `ana2.py`, `poiscal*.py`) to see whether the heal gap closes (target: heal TP 0.8 -> 1.6, life healed 61
-> 120), then the buff/ctrl/attack split is the next valuation to calibrate — the pool alone cannot rank it, the
tournament night is the instrument.

### A field-shaped opponent for the pool, and three valuation arms against it (2026-11-30 13:20-13:40 UTC)

The scripted pool bots cannot rank the buff / control / attack split: our kiter bot is beaten 8-0 whatever the
valuation, and buffer / turtle only ever draw. So `V10/ab/pool_bot.py` grew a `field` style built from the measured
night-1 top-10 mix (heal below 70%, shield when the enemy can reach, fire from the farthest firing cell with the
flame thrower first and toxin next, back off with the MP left). `pool.py --styles field`; it stalls our live build 64
turns on its own (0 cuts), i.e. it reproduces the healer-kiter shape that beat us.

Three valuation arms on `get_13c`, n=4 a side (8 fights each), all 0 cuts / 0 errors:

| arm | W-D-L vs `field` | score | turns | note |
|---|---|---|---|---|
| live 98677f09 (HEAL_W 1.0) | 6-2-0 | 0.875 | 43.5 | |
| + `BUFF_SYNC` | 4-4-0 | 0.750 | 54.4 | buff only in a plan that strikes now / prep within strike reach |
| + `POIS_K` 1.5 | 2-6-0 | 0.625 | 57.4 | confirms the earlier kiter/sniper arm: more poison credit loses |
| + `LEFTOVER_NET` (new switch) | 4-4-0 | 0.750 | 49.2 | greedy leftover spend priced by the damage that lands (shields off, poison unshielded); damage/turn 182 -> 208 |

Read: the current value model is hard to beat on these levers — more poison credit makes us take poison chips instead
of pressure, and gating buffs costs the prep turn. `LEFTOVER_NET` is the one with a real hard-stat shift (+14% damage
a turn) but its W-D-L is inconclusive at n=8 (1.5 fights); it needs an interleaved n=12 round before any upload.
Firing into an absolute shield is not waste either (it burns the shield), which is why the greedy order survives.
Nothing uploaded; the `field` bot and the `LEFTOVER_NET` switch (ladder default off) are local and uncommitted.

`LEFTOVER_NET` cost fix (after the arm above): `leftover_net` built a full `snapshot` of the target on every call, and
was called in the sort key and again in an `any(...)` over all attacks for each candidate item, every pass. It now
reads `relativeShield` / `absoluteShield` directly, memoises per (item, target, shield values) for the leftover call
(a hit that burns an absolute shield changes the key), and computes the cheapest still-positive option once per
pass. Same decisions, unit-checked; the arm above was run on the old version, so the n=12 round re-measures it.

### `ait_duel` LEFTOVER_NET (uploaded 2026-11-30 ~15:45 UTC, before night 3)

On `get_13c`, n=4 a side, 3 interleaved rounds (24 fights per bot per arm), all 0 cuts / 0 errors:

| arm | field | kiter + sniper | head-to-head vs live |
|---|---|---|---|
| live (HEAL_W 1.0) | 3-21-0 (0.56) | 47-0-1 | |
| + `LEFTOVER_NET` (shield lookups memoised) | 7-17-0 (0.65) | 48-0-0 | 10-6 |
| + `BUFF_SYNC` | 6-17-1 (0.60) | 48-0-0 | 8-8 (held) |

`ait_duel` = `{'WARM_FRAC': 0.30, 'HEAL_W': 1.0, 'LEFTOVER_NET': True}`; det verify PASS solo_main 12/12 (vs the HEAL_W
live file) and ait_r5 1/1; uploaded with `tools/equip_v11.py` (all 12 leeks OK, read-back identical), rollback copy
`data/ait/port/v11_live_20261130_healw.min.py`, new copy `v11_live_20261130_lnet.min.py`.

Night 2 (night-2 build, HEAL_W live): **58 / 141, 46-10-44, 0.510** (night 1: 79 / 138, 0.495). Heal TP 0.8 -> 1.3 a
turn, life healed 61 -> 116; still axe 5.4 TP a turn vs the top 20's 0.8, shot distance 2.1 vs 5.2, poison 56 vs 136
a turn, antidotes 0.3 a fight vs 3.0; losses 279 to 250 damage a turn (poison 128 to 48), 8-3-20 vs kiters.

### Phase 0 finding and `ait_duel` LIFE_LEAF (uploaded 2026-11-30 ~15:56 UTC, before night 3)

Phase 0 of the race design (`tools/race/phase0.py`, `tools/race/lifecheck.py`), 600 fights a night replayed, every
second turn start (21k positions night 1, 15k night 2), AUC of wins vs losses:

| scorer | night 1 | night 2 |
|---|---|---|
| life fraction (ours - theirs) | **0.936** | 0.857 |
| raw life lead | | **0.885** |
| raw life lead, queued poison off | | 0.871 (fraction form) |
| live value model (v1, 83 features) | 0.874 | 0.797 (log loss 0.72-0.77, worse than a coin) |
| race_core, kit prior (first cut) | 0.764 | 0.754 |

The value model ranks round 13 positions worse than who has more life. `LIFE_LEAF` (`60_search`): the leaf value is
`0.5 + (our life - queued poison - theirs) / (2 x the larger max life)` instead of the value model; the plan search,
reply, follow-up and score_end terms are unchanged.

On `get_13c`, all 0 cuts / 0 errors: head-to-head vs live (LEFTOVER_NET) **12-4**; field round 1 5-3-0 vs live 4-4-0;
kiter + sniper 16-0. Hard stats in the head-to-head: heal TP 0.95 -> 1.37 a turn, life healed 143 -> 173, shields
(fortress / wall / solidification) 0.59 / 0.53 / 0.83 -> 0.25 / 0.37 / 0.60, bazooka 0.57 -> 1.27, same damage
(307 a turn). det verify PASS solo_main 12/12, ait_r5 1/1. `ait_duel` = `{'WARM_FRAC': 0.30, 'HEAL_W': 1.0,
'LEFTOVER_NET': True, 'LIFE_LEAF': True, 'LIFE_LEAF_PSN': True}`; copy `data/ait/port/v11_live_20261130_lifeleaf.min.py`,
rollback `v11_live_20261130_lnet.min.py`. Antidote arms (`SELF_ANTIDOTE` 200 / 500) were stopped for this: neutral vs
the field bot after 16 fights (2-14-0 vs live 3-21-0).

### One judge for every fight + a learned antidote model (uploaded 2026-11-30 ~21:41 UTC, before night 4)

Night 3 (life leaf live): **39 / 141, 50-25-26, 0.620** (night 2 58 / 0.510). Heal TP 1.3 -> 2.1 a turn, vs kiters 9-5-9,
losses 44 -> 26. Still: buffs on turns 1-2, a dive to distance 1, axe 4.9 TP a turn (top 20: 1.0), poison 57 a turn
(131), antidotes 0.6 a fight (3.3), no pepper. At distance 1 the flame thrower (range 2-8) cannot fire.

**Judge.** The race tried as the single judge (v1-v7: kit damage, heals, shields, nova, buffs, TP split, average lead)
never beat the life lead. Offline (`tools/race/judge_offline.py`, 2,000 fights per set, every 2nd turn start):

| AUC | ladder (real kits via `ladder_equip.py`) | night 1 | night 2 | night 3 |
|---|---|---|---|---|
| life lead (life - queued poison) | **0.725** | **0.922** | **0.845** | **0.841** |
| value model | 0.725 | 0.803 | 0.707 | 0.706 |
| race 1 round / 30 rounds | 0.686 / 0.623 | 0.920 / 0.888 | 0.848 / 0.827 | 0.834 / 0.784 |

Every extra imagined round lowers the prediction (each assumes how both sides play); the race code moved to
`tools/race/race_v11.py`. V11's `judge()` is now the life lead, no switch and no profile: our leek (1v1), the team's
summed life (team fights), against the strongest rival (free-for-all). Ladder offline caveat: the ladder crawl has no
equipment; kits from the items used in a fight are biased (healing kit -> AUC 0.385, the leek being beaten heals).

**Antidote.** The reply model cleansed every time the enemy had an antidote ready and 250+ poison queued, so any poison
plan was written off and the axe won. Night 3 (`tools/race/antidote_use.py`, 413k turn starts with a ready antidote):
cast rate 14 / 19 / 32 / 37 / 45% at 1-150 / -300 / -500 / -800 / 800+ queued (top 20: 14 / 23 / 46 / 56 / 69%). Now
`anti_p(q) = q / (q + 700)` (field prior), blended with this enemy's own casts / skips (2 pseudo-observations); p >= 0.5
cleanses in the reply, below it the queued poison keeps its expected share.

A/B vs live (life leaf 1v1, value model elsewhere), all 0 errors / 0 cuts:

| setting | result |
|---|---|
| round 13 1v1, head-to-head | **14-0-2** |
| round 13 vs field / kiter / sniper | 4-4-0 (live avg 0.66) / 8-0 / 8-0 |
| ladder local, 4 leeks x 2 clones, 80 pairs | 63 vs 62 wins, discordant 1-0 |
| team level 127 / 300 | 3-9-0 (0.62) / 5-2-5 (0.50) |
| small kit level 10 | 11-0-5 (0.69) |

Uploaded with `tools/equip_v11.py` (all 12 leeks, read-back identical); copy `data/ait/port/v11_live_20261130_antidote.min.py`,
rollback `v11_live_20261130_lifeleaf.min.py`. This also changes the ladder (life lead instead of the value model).

### Night 4 (official day 1) + soft antidote expectation (uploaded 2026-12-01 08:03 UTC)

Night 4 at 170 of ~200 fights: **40 / 142, 92-36-42, 0.647** (night 3 0.620). By opponent rank (crawl ranking): 1-20 0.27,
21-40 0.56, **41-70 0.52** (the 20th place: 0.86), 71+ 0.94. Mid-field healers draw us every time (SalomonSanto 5/5,
Proutmouth 5/5, hypernavet 3/3). Vs the same 41-70 opponents: damage dealt 281 / turn for us and for the top 20, but poison
**68** vs **152** a turn; they heal 225 / turn against us (185 vs the top 20); fights 37 vs 26 turns. Our TP: melee 29%
(top 20 10%). Errors: 3 watchdog cuts (one each, turns 36-40).

Cause found in the reply model: p >= 0.5 (queued poison past ~700) = sure cleanse, so all queued poison was written off
and stacking more poison scored as a loss - the axe won. At MAG 399 / STR 389: axe ~320 for 6 TP (melee); flame thrower
~180 direct + ~270 poison for 6 TP (range 2-8); toxin ~450 poison for 5 TP. Fix: always the expectation (poison x (1-p),
reply TP - p x antidote cost). Uploaded on the owner's word before the A/B finished; copy
`data/ait/port/v11_live_20261201_antisoft.min.py`, rollback `v11_live_20261130_antidote.min.py`. Shackle credit dropped
(round 12 h2h 6-10, Payou ladder 2 / 7 discordant).

## Round 2 of week 2 (tournament 14): free-for-all of 10, level 177 (template `data/ait/get_14_tpl.json`)

One build: life 1926, STR 200, WIS 210, AGI 130, RES 390, SCI 70, MAG 126, TP 19, MP 6, 8 cores; bazooka, axe, grenade
launcher; wall, armor, solidification, boxing glove, vampirization, devil strike, crushing, tranquilizer, wizardry,
helmet, slow down, toxin, grapple, inversion, prism, healer bulb, rampart, loam, adrenaline. Nights 09:00 / 14:00 /
19:00 UTC 12-01, official 05:00 UTC 12-02.

**Judge check (server rig, `tools/ait/srv_br.py`, this template, 12 fights, 3 : 4 : 3 leeks):** live single-judge V11
3.67 mean place, value model in free-for-all only (`v11vm`) 5.81, pre-judge V11 6.92. On last week's round-3 template
(teleport hunting) the pre-judge build dealt more damage over 4 fights; on this kit the life judge survives twice as
long. Kept the single judge, variants dropped (patch in the session scratchpad).

**Never used by V11 before 12-01 10:03** (warm-up 1 placed-1st leeks per 10 turns alive: healer bulb 0.8, rampart 0.6,
loam 0.5, devil strike 0.3, boxing glove 0.3): healer bulb (not in the summon list; the bulb AI only attacked), rampart /
loam (ally-only: support is off without a leek ally), devil strike (range-0 circle 3 on the caster: any self-hit plan was
dropped), boxing glove (push not simulated). Added, generic on the kit:
- healing summons (`HEAL_SUMMONS`) before the plan whenever ready, on the free cell farthest from the enemy leeks;
  `heal_bulb_ai` heals the summoner (heal over time whenever ready, the others while it misses 40+), stays within 4
  cells of it on the cell farthest from the enemies; ~1,900 healed per leek-fight in the rig;
- `bulb_care`: TP left after the plan -> rampart / loam on our healing bulb;
- `self_splash`: a self-hit is priced (each hit through our own rel / abs shields) instead of dropping the plan;
  range-0 strikes kept in `usable_from`; self damage 305 over 5 rig fights;
- push: `push_land` (engine getPushLastAvailableCell) in the simulator, push-first plans (group 'push').

Rig, 12 fights, 5 : 5, 0 errors: **new 4.78 mean place (top 3 42%, wins 11.7%, death turn 20.2, kills 1.08) vs live
6.22 (18%, 3.3%, 15.6, 0.67)**; cuts 3 vs 2 (all during warm-up 1, server load). Warm-up 1 on the old file (our first 10
fights): mean place 3.60 vs 5.51 for the others. **Uploaded 10:03 UTC 12-01** (owner's word), copy
`data/ait/port/v11_live_20261201_r14kit.min.py`, rollback `v11_live_20261201_antisoft.min.py`; warm-up 1 fights started
after 10:03 may already run it.

**Opening hold (uploaded 10:53 UTC 12-01, owner: "Build it and rig it, upload if positive").** Warm-up 1 on the old file
(74 crawled fights): mean place 4.52 (others 5.51, placed 1: first hit turn 3.1, placed 2-3: 3.5), we hit first on turn
1.9 (axe dives on turn 1) from 5.3 cells, took 129 / turn from 0.33 hitters (placed 1-3: 83-92, 0.19-0.20), died turn
17.5. `FFA_HOLD_N` 4 / `FFA_HOLD_D` 2 / `FFA_HOLD_T` 2 (60_search score_end + 90_main spend_leftover): while more than 4
enemy leeks live, no non-killing hit on turns 1-2 nor from a cell within 2 of an enemy leek. Rig, 5 fights, live
(kit build) 4 : A (distance only) 3 : B (distance + turns 1-2) 3: **B 3.80 mean place (top 3 60%, wins 27%, kills 1.87)**,
A 6.23, live 6.22. Copy `data/ait/port/v11_live_20261201_holdb.min.py`, rollback `v11_live_20261201_r14kit.min.py`.
Official tests of the kit build (before 10:53, `data/ait/r14test_all/`): first 12 = mean place 3.25 (warm-up 1 old file 4.52).

**Official tests (real entrants, `data/ait/r14test_all` + `r14test_holdb`):** kit build 13 tests mean place 3.46 (0.726),
hold B 16 tests 3.59 (0.712) - equal; both vs warm-up 1 old file 4.52 (0.61). B did change the opening as intended (first
hit turn 4.6 vs 3.2, nearest enemy turns 1-3 at 7.9 vs 4.3 cells, taken 103 vs 144 / turn) but dealt half (69 vs 140 / turn)
and killed less (0.75 vs 1.08). Rig C (turn hold only): kit 6.25, B 4.97, C 5.46 over 8 fights - B kept.
**Leader AppleTree (warm-up 1, 1.88 over 109 fights):** grapples its OWN healer bulb ~14 times a fight (1,554 raw-WIS
buffs on its summon: stackable +30-40 WIS -> bigger bulb heals), boxing glove pushes enemy leeks (391), heavy shields,
0.15 hitters a turn. Tried `bulb_care` grapple-on-bulb + bulb care before the leftover spend: rig 4 fights 6.15 vs live
B 4.85 (kills 0.65 vs 1.15: the leftover finishing shots matter more) - removed (scratchpad bcare_removed.txt). Our
grapple-on-bulb needs the bulb in line: the planner would have to position for it.

**Rig trap:** `srv_br.py` test scenarios run V11's LADDER profile (`mode+mode_3+main`) unless the uploaded copy has
`RIG_AIT = True`; every free-for-all rig before 11:45 UTC 12-01 ran the wrong profile (why rig gains did not carry over).
**Hunter (uploaded 11:55 UTC 12-01, owner: "be more aggressive with our changes between warmups"):** `ait_ffa` layer
KILL_POW 3.0 (a kill's power worth 3x) + opening hold turns 1-2 only (FFA_HOLD_D 0: the distance rule halved our damage on
the official tests). Tournament-profile rig (RIG_AIT copies, 5 : 5): 7 fights hunter 5.31 vs live B 5.69, wins 11% vs 0,
kills 1.11 vs 0.60. **Official tests: hunter 10 = mean place 2.60 (0.822), 3 wins** - kit build 3.46 (13), B 3.59 (16).
Copy `data/ait/port/v11_live_20261201_hunt.min.py`, rollback `v11_live_20261201_holdb.min.py`. Warm-up 2 (14:00) plays it.
**H3 (KILL_POW 5, live 12:22-12:24 UTC):** tournament-profile rig 5 fights 4.00 vs hunter 6.60 / H2 (no hold) 5.53, but
official tests 5 = 4 3 8 6 8 (mean place 5.80) vs the hunter's 2.60 -> reverted to the hunter at 12:24:29. Even with the
right profile, V11-vs-V11 rigs mislead on attitude changes (kill appetite, hold); only the official tests / warm-ups decide.

**Warm-up 2 (14:00-15:00 UTC 12-01, hunter, 65 fights, crawl via `tools/ait/live/`):** mean place 4.32, 7 wins (10.8%) -
warm-up 1 old file 4.52; placed-1 leeks deal 174 / turn and take 81, we dealt 128 and took 154. We reached the last two
17 times: 7 wins / 9 losses / 1 draw. 63% of our turns dealt no damage (placed 1: 50%); slow_down + tranquilizer 0.69 casts
a turn (placed 1: 0.28): slow x3 + tranquilizer then step back - the reply model counts the denied MP as a reply avoided.
An MP-denial weight `SHK_MP_W 0` in `ait_ffa` was rigged (12 fights 5.51 vs hunter 5.49, slow_down 15.2 -> 11.6 a fight)
and dropped: neutral, and a per-shape profile knob (owner: "we want agnostic, adaptable AI in the end").

**Battle-royale power (engine `State.giveBRPower` / `onPlayerDie`):** every entity +2 power at every new turn (permanent);
a kill gives the killer 10 power (2 for a summon) + half the victim's power. Power multiplies every hit by (1 + power/100):
FdHP (11 kills) grenaded us for 557 / 560 where the base is ~190 (fight 55169313, we were at full life vs its 1338).
Who wins the last-two duel (1,436 duels of warm-up 2): life leader 59%, power leader 75%, leader on life x (1 + power/100)
77%. Ahead on life but 20+ power behind: 31% (us 1 / 6). Subagent study over warm-ups 1 + 2 (2,407 fights, 1.05M pairs
of leeks alive together, scripts + outputs `tools/ait/live/judge_study/`): who outlasts whom - life 68.9%, life x (1 + p/100)
70.2% (6-4 alive 73.4%, 3 alive 74.1%, 2 alive 77.3% vs life 70.5 / 65.8 / 63.5); queued poison off the life +0.5;
a kill's power gain fits the engine's formula (x1-1.5), the rest of the apparent kill value is stronger AIs making kills.
With 10-7 alive life barely ranks (24% of pairs tied before turn 5): distance to the nearest enemy (1 cell ~ 19 HP) and
enemies within 10 cells (~68 HP each) do - not modelled yet.

**Power judge (live 15:06:11 UTC 12-01, copy `data/ait/port/v11_live_20261201_pjudge.min.py`, md5 638e6308):** the hunter
+ judge life x (1 + power/100). Official tests 4 (all after the upload): places 3 4 1 5 = 3.25, dealt 169 / turn, taken
119, kills 1.75, 0 errors; its one duel (55171292) started 1760 vs 1884 life and we attacked and won. Rig 4 fights vs the
hunter: 6.50 vs 4.50 (one cut on a judge leek at turn 9) - the rig and the tests disagree again. Daily tests: 0 left on 12-01.

**Generic judge (built 12-01 ~16:00 UTC, NOT uploaded; = V11/src at commit time, copy
`data/ait/port/v11_cand_20261201_generic.min.py`):** one rule for every fight. `judge` = expected share of the opposing
sides we outlast; side strength = sum of max(0, life - queued poison) x (1 + power/100); P(outlast a side) = 0.5 + 0.5 x
(us - side) / the larger full strength. Duel / team = one side (numerically identical to the old judge, checked on 20,000
random positions incl. team fights after our teammates die); battle royale (`ffa_sides()`: FFA_N > 1 and fight type 3) =
one side per enemy leek, the mean = expected place. A kill in the plan applies the engine rule (`kill_power`,
`judge_kill`): our power + 10 + half the victim's, the victim outlasted - KILL_POW / kill_bonus / FFA_KILL / ffa_self
removed, `ait_ffa` is now empty. Review subagent found 4 bugs, all fixed + tested: follow-up "chase" kills scored 0.95
(> a real kill) in a free-for-all (rig kills 0.20 a fight before the fix, 0.85 after), the focus dying in its reply skipped
the other leeks' threat, FFA_N > 1 also fires in team fights after teammates die (now fight type decides), a kill shrank
the judge's scale. Prod API team ids read 0 for all 10 leeks of a battle-royale rig - not usable. Rig after fixes (4 fights
5 : 5 vs the power judge): 5.80 vs 5.20, kills 0.85 vs 0.95, one cut on a generic leek (turn 9) - inconclusive by design.
Kill value is now ~+0.08 judge units (10 alive) vs ~+0.7 under KILL_POW 3: less forced hunting; only real fights tell.
