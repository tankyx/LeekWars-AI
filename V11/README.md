# V11: one AI file for every leek and every fight

V11 is one LeekWars Python AI file, `V11/v11.py` (upload the minified copy `V11/v11.min.py`). It replaces six files:

| replaced file | V11 profile | who / when |
|---|---|---|
| `v10.py` (built by `tools/v10_modes.py main`, reference `V10/ab/lad_main_so.py`) | `main` (the file defaults) | Kirby54, Zoulman, Cure and godson leeks; anyone not listed below |
| `v10_gtgabi.py` (reference `V10/ab/lad_gt_so.py`) | `gt` | GTGabi (leek 129288) |
| `v10_payou.py` (Payou's dep9 covid branch, reference `V10/ab/lad_payou_so.py`) | `payou` | Payou (leek 129296) |
| the garden-mode tables in those files (`MODE_SW` / `MODE_TYPE_SW`) | `mode` + `mode_<type>` | garden fights of type 1 farmer, 2 team, 3 battle royale, 5 war, 6 chest hunt |
| the AI-tournament files (round 5: `V10/ab/ait_r5c.py`; round 6, level 10: `V10/ab/ait_r6kx.py`) | `ait` + `ait_<shape>` (+ `ait_small` below level 100) | AI tournaments (imposed builds) |

The code is the union of the live patch chain (ladder, Payou's covid branch, the garden modes) and the tournament steps
of round 4 and 5, plus the reply-model fixes of `tools/mk_reply.py`. All of it sits behind switches. **Every switch's
file default is the ladder (main) value**: with no profile applied, the file plays `V10/ab/lad_main_so.py`.

## Layout

```
V11/
  src/HEADER.txt       first line of the generated file
  src/00_compat.py     runtime helpers, budget (refresh_budget, over / over_cpu, CPU_STOP)
  (05_value_data)      NOT in src: generated at build time from data/prod/value_mono.json (as tools/v10_build.py)
  src/10_items.py      item rules (Item, fx_self ...)
  src/20_state.py      snapshot of a leek + readiness
  src/30_rules.py      expected effect of one item use
  src/40_value.py      value model
  src/50_sim.py        geometry (geo / geo_ev) + applying a plan
  src/60_search.py     two-ply plan search, enemy reply model (Ctx, enemy_reply, _reply_best)
  src/80_boss.py       Fennel King boss mode
  src/82_pumpkin.py    Evil Pumpkin + riddle
  src/84_squad.py      squad play (BlackBooks playbook)
  src/88_profile.py    THE profile table, detect_context(), apply_profile(), bind_dispatch()
  src/90_main.py       turn loop (turn() calls apply_profile() first), focus, support, turrets, chests ...
  src/95_tournament.py summons + summon-only buffs, the round-4/5 additions (b_laser, drip, heal weapons, SUM_PRE ...)
  merge/profile_template.py   the 88_profile source used by --merge (@MODE_SW@ is filled from the chain)
  merge/v11_merge.py          last --merge output
  v11.py / v11.min.py         build outputs (do not edit)
```

The module boundaries are the `# ---- NN_name` markers of V10/src plus three split points inside the old 80 / 90 code;
nothing is reordered, so `V11/src` concatenates back to the merged file byte for byte.

## Build

```bash
python3 tools/v11_build.py --from-src   # the normal build: V11/src -> V11/v11.py + V11/v11.min.py (minify of tools/upload_v10.py)
python3 tools/v11_build.py --check      # re-derive the superset from today's patch chain and compare with V11/src (byte-identical)
python3 tools/v11_build.py --merge      # only the re-derivation -> V11/merge/v11_merge.py
python3 tools/v11_build.py --split      # re-derive and OVERWRITE V11/src (only to restart from the chain)
```

`--check` holds as of the day V11/src was split (2026-11-27). Once V11/src is edited, the source tree is the truth and
`--check` is expected to fail; the patch scripts are history. First src edit: 2026-11-27 14:10 UTC (Payou
self + air-swing crash fix, d1c51f48) - `--check` fails from that commit on, by design.

Merge recipe (`tools/v11_build.py` docstring has the details; every patch script runs unmodified on temp copies,
nothing under `data/` is written):
1. `tools/v10_modes.py`'s chain on Payou's branch (`V10/ab/dep9_payou.py`): build_r2f -> build_r3 -> mk_hunt ->
   mk_support -> mk_turret TUR_FORCE=40 -> mk_ff -> mk_chest (applied as one patch, as `v10_modes.chain`);
2. tournament steps: mk_blaser -> mk_r4y -> mk_mage -> mk_r5 HEAL_WPN_WIS=0;
3. Payou's plan-loop terms (`v10_modes.payou_loop`, POIS_K kept) and `v10_modes.build()`'s ladder edits;
   every switch to its ladder value, SELF_ORDER=True;
4. `tools/mk_reply.py REPLY_KILL=False REPLY_INV=False`;
5. V11 gates and the profile layer (below).

Gates V11 added on top of the chain (each one off = the reference file's code):
- `FF_HEAL` (ladder False, ait True): mk_blaser's heal netting in the friendly-fire cost (`ff_cost`), which was ungated
  and changed the ladder's garden-mode fights;
- `COVID_SPREAD` also gates the `V10C` covid log line and two Payou-only computations nobody else reads
  (`Item.propag`, `Ctx.a_anti`: ops only);
- `tools/v11_port.py <patcher> [ladder values] [--skip=<anchor text>] [--dry]` replays a one-file V10 tournament
  patcher (tools/ait/mk_*.py) onto V11/src (each anchor in exactly one module); used once for mk_r6.py on 2026-11-29
  (the REPLY_BUFF reply opener was hand-ported into `_reply_best`). Verified: solo_main / solo_gt / solo_payou /
  ait_r5 det PASS vs the committed V11 (gt / payou with the reference forced to the same profile).
- `OPP_MODEL` (off everywhere, NOT adopted, 2026-11-29): in-fight opponent model in 60_search.py. `opp_watch()` (turn
  start) / `opp_end()` (turn end) read the focus's chip cooldowns: a self shield / heal / damage buff with a cooldown
  is "cast" when its cooldown is back at its base, a "chance" when it was <= 1 at the end of our previous turn (heals:
  only while it missed more than half the heal; shields binned by our threat). After `OPP_MIN` chances a shield cast
  >= `OPP_ON` goes up first in its reply; a heal / buff cast <= `OPP_OFF` leaves the reply. Log `V11O T<n> habits`.
  Round 6 pool: reply calibration 0.83 -> 0.94 (actual / predicted), score 0.625 vs 0.637 off over 240 fights an arm.
- `HEAL_W` (off everywhere, under test, 2026-11-29): plan credit for the life we heal this turn, weighted like the
  damage we deal (`k_aggr x HEAL_W x healed / our max`, net of self-harm, capped at max life). Damage had that credit,
  heals only the leaf's. Round 6 pool: we cast bandage on 15% of our turns missing 80+ HP, enemies on 95-100%.
- `HEAL_WPN_WIS = 0` means no WIS gate at all (r5c), not `>= 0`;
- `SUMMON_CHIPS` is rebuilt from `SUMMON_BASE` + `SUM_PRE_CHIPS` after the profile (it was computed at import);
- `bind_dispatch()` re-binds what the module bound at load time from switches: `geo` (REPLY_LOS), `Ctx.enemy_cells`
  (REPLY_VACATE), `enemy_reply` (RISK_W), `over` / `CHK_N` / `CHK_E` (CPU_STOP). Items (`Item.fx_self` reads SUMMONS)
  are only built inside turn(), after the profile.

## Profiles and contexts

`88_profile.py` holds the only table (`PROFILES`). Once per module load, at the top of the first `turn()` (before
`refresh_budget()`), `apply_profile()`:
1. `detect_context()` (never raises; logs `V11C T1 type=.. ctx=.. boss=.. -> origin/shape conf=.. role=..`):
   - origin: `Fight.context` 4 = AI tournament (`ait`); 1 challenge, 2 garden, 3 event, 5 BR = not; 0 (test) = not,
     unless `RIG_AIT` and the kits are mirrored; unreadable = AI tournament only if the kits are shared across the sides
     (one level, few kits) AND every leek id is negative. Bosses (Fight.type 4 or mobs only) = `boss`.
   - shape: duel / squad (farmer: one AI per side) / ffa / team_turret / team_mixed / chest_hunt / colossus / boss.
2. picks the layers, lowest first: `mode` + `mode_<Fight.type>` (garden types 1/2/3/5/6, not in AI tournaments) <
   `ait` + `ait_<shape>` (+ `ait_small` when our leek is below `SMALL_LVL` = 100: a kit-derived layer, any round;
   round 6 fixes, see 88_profile.py) (AI tournaments) < leek (`gt` / `payou` by `Fight.me.leekID`, then by name; never in AI
   tournaments: names are anonymised and builds imposed; everyone else = `main` = no layer);
3. merges them into one dict, assigns the globals in one go, calls `bind_dispatch()`, logs `V11P T1 profile <layers>`
   (and the old `V10M mode N` line when the mode layer is on).

Forcing (local tests, rigs): `FORCE_PROFILE = 'main' | 'gt' | 'payou' | 'ait' (= 'ait_r5') | 'farmer' | 'team' | 'br' |
'war' | 'chest'`. `main` / `gt` / `payou` play like their reference file, modes included (the mode layer still follows
Fight.type); `ait` plays like ait_r5c whatever the fight; a garden type name forces that mode in any fight.
`FORCE_CONTEXT = {...}` overrides fields of the detected context (e.g. `{'origin': 'ait'}`); `RIG_AIT = True` makes
mirrored test fights count as AI tournaments.

Unverified on prod (the first live `V11C` / `V11P` lines settle them): `Fight.context == 4` in AI tournaments,
`Fight.me.leekID` (the name fallback covers it), the sign of tournament leek ids.

## Adding a fix

1. Add a switch next to the code in `V11/src`, its default = the ladder value (off), and gate the new code on it.
2. Put its values in `PROFILES` (88_profile.py) for the profiles that should play it.
3. Never add a patch script; never put a leek name / id anywhere but `LEEK_IDS` / `LEEK_NAMES`.
4. If the switch feeds something bound at load time, re-bind it in `bind_dispatch()`.

## Verification rule

Before any upload, every profile must reproduce the file it replaces in det mode (identical actions on the same
seeds): `python3 verify.py <reference> V11/v11.py <context> --mode det` (the a5 equivalence harness, kept in the
V11 session scratchpad `v11/a5/verify.py`; copy it into tools/ to keep it) for solo_main, solo_gt, solo_payou, farmer,
team, br, ait_r5 (FORCE_PROFILE is rewritten in a temp copy). Run the A/A (reference vs itself, `--profile none`) first. A change meant to alter behaviour is checked the
same way on the profiles it must NOT touch, and A/B-tested on the ones it should.
Also: `python3 -m pyflakes V11/v11.py | grep "undefined name"` (only bridged API names: Fight, Field, Cell, System,
Debug, Network) and a static switch dump per forced profile against the reference files.
