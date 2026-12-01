# HANDOVER — AI tournament week 2, round 2 (tournament 14), 2026-12-01 ~16:30 UTC

Read first: `CLAUDE.md`, the memory index (`~/.claude/projects/-home-ubuntu-LeekWars-AI/memory/MEMORY.md`, esp.
`ai-tournaments.md`, `v11-unified-ai.md`), and `docs/ai_tournament_findings_2026-11.md` (bottom = round 14, newest last).

## Owner rules that apply here (non-negotiable)
- Goal on the ladder: four main V10/V11 leeks at 3000 talent; only a 1-2 week talent trend counts.
- **One generic, adaptable AI** (owner: "we want agnostic, adaptable AI in the end"; "I dont want the switch"; "here are we
  split the scripts again"). No per-round scripts, no per-round switches. Fixes go into the shared V11 code; behaviour must
  follow from engine rules + fight state. `PROFILES` in `V11/src/88_profile.py` is legacy - shrink it, do not grow it.
- **Validate on the real field**: official tournament tests (`/ai-tournament/test`, 50 a day, they run the REGISTERED file)
  and the warm-ups. V11-vs-V11 server rigs (`srv_br.py`) only catch errors / cuts; they called attitude changes wrong 3 times.
- **Multi-accounting is prohibited in AI tournaments** (no godson / Cure registrations, not even for extra tests).
- Overwriting a live server AI file needs the owner's word (standing licence: "be more aggressive with our changes between
  warmups", "upload if positive"). Report a drop first, never revert on your own.
- No ladder fights on test builds. Never `pkill -f` (it killed our own shell): kill by explicit PIDs.
- Commit only when asked; push only when asked. Credentials only in untracked `tools/config.json`.
- Never run two pool.py at once; local fights `-j 3` max. No Python stdlib imports in guest (AI) code without a guard.

## Tournament 14 (round 2 of week 2)
- Free-for-all of 10 (mode 3, fight type 3 = battle royale), level 177, life 1926, STR 200, WIS 210, AGI 130, RES 390,
  SCI 70, MAG 126, TP 19, MP 6; bazooka / axe / grenade launcher + 19 chips (template `data/ait/get_14_tpl.json`).
- Score = mean place (place 1 = last alive; leeks alive at the end share the top places).
- Schedule (UTC): warm-up 3 **2026-12-01 19:00**, **official night 2026-12-02 05:00**. Registration for rounds 14-16 =
  `10.0/V10/v11.py` on the main account (Virus / Brocanteur).

## What is live / what is ready
| file | content | where |
|---|---|---|
| `10.0/V10/v11.py` (server, registered) | **power judge**: hunter (`ait_ffa` KILL_POW 3, opening hold turns 1-2) + judge life x (1 + power/100) | live since 15:06:11 UTC 12-01; copy `data/ait/port/v11_live_20261201_pjudge.min.py` (md5 638e6308) |
| rollback | hunter | `data/ait/port/v11_live_20261201_hunt.min.py` (md5 8151fd24) |
| **candidate, NOT uploaded** | **generic judge** (= `V11/src` at this commit) | `data/ait/port/v11_cand_20261201_generic.min.py`, build `python3 tools/v11_build.py` -> `V11/v11.min.py` |

Ladder files (`v10.py`, `v10_gtgabi.py`, ...) were NOT touched by today's work; this V11 code reaches them only via
`tools/deploy_v11.py` (do not run without the owner). Solo fights have 0 power: the judge is unchanged there.

## Results so far (round 14, mean place, lower is better)
| build | official tests | warm-up |
|---|---|---|
| old file (antisoft) | - | warm-up 1: 4.52 (74 fights) |
| kit handling | 3.46 (13) | |
| hold B | 3.59 (16) | |
| hunter | 2.60 (10, 3 wins) | warm-up 2: **4.32 (65 fights, 7 wins)** |
| H3 (KILL_POW 5) | 5.80 (5) | |
| power judge | 3.25 (4, 1 win) | warm-up 3 = 19:00 |
| generic judge | - | - |
Official tests are noisy (the hunter's 2.60 became 4.32 on the warm-up). Placed-1 leeks: ~175 damage / turn dealt, ~81
taken, 4.1 kills; us (warm-up 2): 128 / 154 / 1.05.

## What was done today (details in the findings doc, bottom)
1. Antidote expectation fix (08:03), all unhandled round-14 kit items, opening hold, hunter (kill value x3), H3 tried and
   reverted, server trash emptied twice (owner request), scripts cleaned.
2. Warm-up 2 analysis: we lose the last-two duels from life leads; the cause is **battle-royale power** (engine: +2 power a
   turn, kill = 10 + half the victim's; power multiplies all damage). Life x (1 + power/100) predicts duels 77% vs 59% for life.
3. Power judge uploaded (15:06), 4 official tests 3.25 (tests for 12-01 exhausted).
4. **Generic judge** built (not uploaded): one rule for every fight - expected share of opposing sides outlasted, side
   strength = life x (1 + power/100); battle royale = one side per enemy leek; kills apply the engine power rule. KILL_POW
   and the `ait_ffa` profile are gone. Duel / team / ladder judgement numerically unchanged. 4 review bugs fixed.
5. Live crawler + analysis scripts moved into the repo: `tools/ait/live/`.

## Next steps (in order)
1. **Warm-up 3 (19:00 UTC)**: crawl it live (below), compare with warm-up 2 (4.32): mean place, wins, last-two duel record,
   damage dealt / taken per turn, kills, no-damage turn share.
2. **When the official tests reset** (time not confirmed; check `python3 tools/ait/br_test.py 14 1 data/ait/r8test` prints
   "N tests left today" - it SPENDS one): upload the generic judge to `10.0/V10/v11.py` (read live first, check it equals the
   pjudge copy, keep the rollback, read back), run ~25 official tests, tally only fights dated after the upload.
3. **Before 05:00 UTC**: the build with the better real-field numbers (tests + warm-up) goes on `10.0/V10/v11.py` for the
   official night; tell the owner which and why. The night freezes the file at its start.
4. Watch the ladder talent trend (`data/ladder/talent_log.csv`, nightly cron `tools/daily_garden.py`): the V11 code is
   shared; report any drop.

## What to watch
- **Kill appetite**: the generic judge values a kill ~+0.08 judge units (10 alive) vs ~+0.7 under KILL_POW 3. If kills per
  fight fall well below the field's placed-1 rate (~4) and places get worse, the judge misses something real (e.g. a kill
  also removes a damage source hitting us next turns) - fix it in the model, not with a weight.
- **Watchdog cuts** (`too_much_ops` in our logs): a cut turns our AI off for the rest of the fight; rigs show ~1 per 4-fight
  rig under load (both arms). Count cuts per arm in every test.
- **slow_down / tranquilizer spam** (0.69 casts a turn vs 0.28 for winners): the reply model credits denied MP as a reply
  avoided; still unfixed in a generic way.
- Errors: `br_ab.py read <dir>` / `srv_br.py` logs show "V10 errors / cuts / other error lines" per fight.

## Axes of improvement (generic, data-backed)
1. **Early positioning (10-7 alive)**: life barely ranks there; distance to the nearest enemy (~19 HP per cell) and enemies
   within 10 cells (~68 HP each) predict who outlasts whom (`tools/ait/live/judge_study/early*.py`). Put a threat-exposure
   term into the judge / end-cell scoring that comes from the engine geometry, not a constant.
2. **Reply model vs MP denial**: count only the reply the enemy really loses (it still has bazooka range 8-12 with 6 MP);
   removes the slow_down spam without a weight.
3. **Damage output**: placed-1 leeks deal ~175 / turn vs our ~128; they fire bazooka + grenade more, axe less. Check why the
   planner prefers axe dives / shields when a ranged shot is available (no-damage turns 63% vs 50%).
4. **Healer bulb as a power gift**: our bulbs die and give the killer 2 + half their power; leader AppleTree grapples its own
   bulb (raw WIS) ~14 times a fight - a grapple-on-bulb attempt lost on rigs (positioning needed).
5. Remove the remaining shape knobs (`FFA_HOLD_*`, `ait_duel`, `ait_small` layers) by replacing each with the engine fact it
   stands for; measure each removal on official tests.

## How to monitor
- **Live crawl of a tournament night** (`tools/ait/live/`):
  `nohup tools/ait/live/crawl_night.sh <out>/all <night> <HHMM start UTC> 14 55165643 > <out>/go.out 2>&1 &`
  (waits until HHMM, finds the newest fight id with `frontier.py`, runs 4 `follow.py` walkers; they exit when the night's
  progress is done). Warm-up 2 was crawled with night 2; check the `progress` keys of `GET /ai-tournament/get/14` for warm-up 3 / the
  official night before starting (the walkers stop when that key reports done == total).
- **Night report**: `python3 tools/ait/br_night.py files <out>/all Brocanteur` (our leek is named Brocanteur in round 14;
  per-fight place + table us vs placed 1 / 2-3 / ... + item use per 10 turns).
- **Endgames / duels**: `tools/ait/live/endg.py <dir> Brocanteur` (life at 3 and 2 left), `duels.py` (per-side duel stats),
  `duelpow2.py` (duel predictors incl. power), `duelturns.py <fight.json> Brocanteur <turn>` (turn-by-turn log),
  `nodmg.py` (no-damage turn share by placement), `shkturns.py` (slow_down / tranquilizer turns).
- **Official tests**: `python3 tools/ait/br_test.py 14 <n> data/ait/r8test` (saves fight + our logs; prints tests left).
  Tally by upload time: adapt `tools/ait/live/tally_tests.py` (cut times are hard-coded per build).
- **Server rigs (errors / cuts only)**: make a copy with `sed 's/^RIG_AIT = False /RIG_AIT = True  /' V11/v11.py`, upload it
  with `python3 tools/ait/up.py <copy> <slot>` (slots in use: `v11all`, `v11ad`, `huntrig`, `liverig`), then
  `python3 tools/ait/srv_br.py data/ait/get_14_tpl.json <n> data/ait/br_srv/<name> 10.0/V10/v10_chk_<a>.py:5 10.0/V10/v10_chk_<b>.py:5 seed0=N`
  and `python3 tools/ait/br_ab.py read data/ait/br_srv/<name>`. Without `RIG_AIT = True` the rig plays the LADDER profile.
- **Live file check**: read `10.0/V10/v11.py` through `LWSession('main')` `POST /api/ai/read {path}` and compare with the
  copies in `data/ait/port/` (see the upload snippet pattern in the findings doc / `tools/ait/up.py`).

## Repo notes
- Raw fight dumps are NOT in git (fight caches, boss fights, rig / night crawls, single-fight JSONs: ~1.3 GB, regenerable
  from `/fight/get/<id>`); they stay on disk under `data/` and are listed in `.gitignore`.
- Branch `ait-tournament-week1`.
