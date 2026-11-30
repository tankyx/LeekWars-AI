# V11 race evaluation: a position value derived from the rules and the opponent

Status: design, 2026-11-30. Nothing implemented. Owner asked for an AI that adapts by construction, not one tuned
per round.

## 1. Why

V11's search is sound: it generates our plans, simulates them with the engine's formulas (`30_rules.apply_item`),
searches the enemy's best reply (`enemy_reply`, ply 2) and our follow-up (`follow_up`, ply 3). What judges the
resulting position is the learned value model: `_leaf` (`60_search.py:1159`) returns
`value(features(...))`, a P(win) trained on our level-300 ladder fights.

Probe of that model on the round 13 night-2 build (life 2497, STR 389, MAG 399), both sides at 1,500 life, turn 6,
5 cells apart (baseline P(win) 0.42):

| change | model P(win) |
|---|---|
| enemy at 200 life (we dealt 1,300) | 0.57 (+0.15) |
| we are at 200 life | 0.31 (-0.11) |
| we cast a 200 absolute shield | 0.55 (+0.13) |
| we cast a 20% relative shield | 0.57 (+0.15) |
| we carry 800 queued poison | 0.34 (-0.08) |

Life barely registers; shields and buffs dominate; clearing 800 poison is worth less than any shield. That matches
what the field did to us: night 2, the top 20 deal 156 of 288 damage a turn as poison, cast 1.9 antidotes a fight
and heal 2.3 TP a turn; we use the axe for 5.4 TP a turn, cast 0.0 antidotes and heal 1.1. We lose 6-0-12 to kiters.

On top of the model, `score_end` (`60_search.py:2020`) adds hand corrections, each a switch tuned on some setting:
`k_aggr` damage credit, `HEALABLE_W`, `POIS_K` (inside `lasting`), `HEAL_W`, `EXCH_W`, `SHIELD_HOLD_W`,
`SELF_ANTIDOTE` / `SELF_ANTI_MIN`, `ANTI_LAST`, `COV_*`. They exist because the model's priorities are wrong
somewhere, and each one is right only where it was measured. Retraining the model per round, or a hand-weighted
evaluator, would repeat the same failure on the next template.

## 2. Goal and acceptance

The position value is computed from the game's rules, the two kits as they are, the current state, and what this
opponent has actually done in this fight. No trained weights, no per-setting constants.

Adaptability is the acceptance test, not one win rate: the same code, with no profile entry, must be at least as
good as the live build in every setting of the matrix in section 7 and better where the live build has a known
blind spot. A setting that needs a tweak to pass is a failure of the design.

Non-goals: changing plan generation, the simulator, the reply search or the follow-up. The race replaces only the
judge (and the corrections stacked on it).

## 3. Where it plugs in

`RACE_EVAL = False` (ladder default), a switch like the others, in `60_search.py`.

- `_leaf`: the two `value(features(...))` calls (`v_no` after the reply, `v_f` after our follow-up) become
  `race_value(cx, a, b, turn + 1, d, our_turn_next=True)`. Everything before them stays: poison tick, the reply,
  the other leeks' threat, the follow-up, `CHASE_KILL`, the one-turn poison kill.
- `score_end`: under `RACE_EVAL` the additive corrections are off (`k_aggr` credit, `HEALABLE_W`, `HEAL_W`,
  `EXCH_W`, `SHIELD_HOLD_W`, the COVID and antidote credits). Their effects are inside the race: damage dealt is
  the enemy's lower life, healing is our higher life, queued poison is scheduled damage, a shield only matters if
  the race has hits for it to absorb, an antidote is the poison schedule it removes.
- The value model stays in the code and stays the ladder judge until the race beats it there (section 7).

## 4. The race

Input: the leaf state (`a` = us, `b` = the enemy, after the reply and the follow-up, our turn next), the distance,
the turn, and per-side rates (section 5). Output: P(win) for us.

### 4.1 Simulation, not a formula

Shields, buffs and poisons have durations, heals have cooldowns, the fight has a 64-turn limit. A closed form
would need assumptions; a short deterministic turn loop needs none. For k = 1 .. H (H = until a side dies or the
turn limit, capped at 20 turns):

1. Start of the actor's turn: its queued poisons tick (`groups['poison']` and the per-turn schedule from the
   effects' remaining turns, which `snapshot` already reads), erosion as in `enemy_reply`. Poison ignores
   shields (engine `EffectPoison` has no shield term).
2. The actor heals if the heal rate says so this turn (5.2), capped at its max life.
3. The actor deals its direct damage rate to the other side through the other side's live shields: relative
   shield first, then absolute per hit (5.1 gives hits per turn), as in `30_rules`.
4. The actor adds its poison rate to the other side's schedule (amount x turns, as the item defines).
5. Durations count down: shields, buffs and shackles expire at their real turn counts, so a 3-turn shield
   absorbs for 3 turns and no longer.
6. Antidote: a side with an antidote in its kit clears its schedule when the queued poison exceeds what the
   antidote costs it in damage not dealt (its TP x its damage per TP). Derived, not a threshold: 3 TP of a
   kit that deals 54 per TP is worth clearing 162+ of poison.

### 4.2 From the race to P(win)

The loop gives the turn each side dies (or none before turn 64). Damage jets are uniform between an item's min
and max, so each rate has a known variance (from the items, not tuned). Let `m` be the margin in turns (their
death turn minus ours, with turn order), and `s` the standard deviation of the margin from the jet variances
accumulated over the race. P(win) = Phi(m / s). Both alive at turn 64: the draw, worth 0.5 (the tournament
counts a draw as half a win; on the ladder draws cost talent, see section 8).

Properties to check by unit test before any fight (the probe of section 1, reversed):
- enemy at 200 life vs us at 1,500 is close to a won race unless they out-heal our damage;
- 800 queued poison on us is worth what it removes from the race (about a third of our life on this build);
- a 200 absolute shield is worth the hits it absorbs in its duration, which is small against poison;
- two healers out-healing each other's damage come out at 0.5 (the draw), not at a win for the side with buffs.

## 5. Rates: the kit prior and the observed opponent

### 5.1 Kit prior (computed once per turn, per side, in `Ctx`)

From the side's items at its current stats (`apply_item` on copies, like `a_vals` / `kill_dmg` already do):

- **Direct damage, poison, heal per turn**: the best TP-feasible mix per turn, with each item's availability
  averaged over its cooldown (`cost`, `cooldown`, `max_uses`), weapon switches costing 1 TP. Greedy by value per
  TP, the way `follow_up` orders its attack; computed for each distance band the item ranges allow.
- **Engagement distance**: the side with the longer reach (`mp` + max range) can hold its preferred distance;
  the other side's items that cannot reach that distance deal 0 there. The prior is the current distance.
- **Hits per turn**: the number of direct-damage uses in the mix (absolute shields subtract per hit).
- **TP split**: prior = attack with the TP left after the reactive heal (the same heal-first rule `enemy_reply`
  uses: a ready heal goes up when the missing life exceeds half of it).

### 5.2 Observed opponent (updated once per our turn)

The fight shows what this opponent really does. V11 already watches part of it (`opp_watch`, `anti_watch`,
`OPP` / `ANTI_OBS` in `60_search.py:40-136`). Extended to the race quantities, measured from our side at the start
of each of our turns:

| quantity | measured from |
|---|---|
| direct damage on us | our life lost minus poison ticks minus self-harm since our last turn |
| poison applied | new poison effects on us with the enemy as caster (amount x turns) |
| heal done | enemy life gained (net of its poison and our damage, which we know) |
| shield / buff TP | cooldowns reset since last turn (as `opp_watch`) |
| antidote | cooldown reset (as `anti_watch`) |
| engagement distance | the distance at the end of its turn |

Blend: `rate = (n0 x prior + sum of observations) / (n0 + n)`, with n0 = 2 turns. Two turns of evidence weigh
as much as the kit prior; after six turns the opponent's habits dominate. n0 is the only free number in the
design; section 7 checks that the result is not sensitive to it (n0 = 1, 2, 4).

The same blend applies to our own rates from our realised turns: if our plans keep dealing less than the
prior says (we cannot reach a kiter), the race learns that within the fight too.

## 6. Cost

The prod value net costs about 41k counted ops per call (memory: prod Python, `40_value`). The race is a loop of at
most 20 turns over a handful of numbers per side, plus a schedule of at most a few poisons: estimated 2-4k ops,
cached by the existing leaf memo (`_LEAVES`, keyed on the state signature). The kit prior is per turn, not per
leaf. Expected: cheaper than today, which matters under `WARM_FRAC` 0.30 and the watchdog. Measured in phase 2
with the ops counters before any A/B.

## 7. Plan and test matrix

**Phase 0, offline calibration (no AI change).** From crawled fights, rebuild the race inputs at the start of
each turn (life, max life, effects from action 302, kits from the template) and score who wins. Compare with the
value net on the same states: AUC and calibration, per setting. Data: round 13 night 1 (old build) and night 2
(new build), about 14,000 fights; round 6 small-kit fights; a ladder sample from `data/prod`. If the race does not
predict better than the value net on the tournament fights, stop here and rethink before touching the search.

**Phase 1, `race_value` + `RACE_EVAL`.** Kit prior only. Unit tests: the section 4.2 properties on hand-built
states. Local smoke on the generator, then scratch-file server fights for errors and cuts.

**Phase 2, observed rates.** `opp_watch` extended to the 5.2 table; the blend; ops measured per turn.

**Phase 3, A/B matrix.** Same code, no profile entry; each arm vs the live build, interleaved rounds:

| setting | opponents | what must hold |
|---|---|---|
| round 13 night-2 build (`get_13c`) | `field`, kiter, sniper, buffer, turtle, mirror vs live | >= live everywhere, better vs `field` and in the mirror |
| round 13 old build (`get_13b`) | the same | >= live (no template-specific gain) |
| clones of night-2 opponents that beat us | `clone_prof.py` from their crawled fights (4-6 players) | better than live: the real blind spot |
| round 6 small kit | the round 6 pool | >= `ait_small` (r6kx + HEAL_W) |
| ladder | `solo_main` det verify, the A/B harness vs live V11 | >= live before it becomes the ladder judge |

Hard stats reported per arm, not only W-D-L: antidote casts when 400+ poison is queued on us, heal TP per turn, damage per
turn and its poison share, buff and shield TP per turn, 0-damage turns, cuts and errors. The n0 sensitivity
(1 / 2 / 4) runs on the `field` and clone settings.

**Phase 4, rollout.** Tournament first (the `ait_*` profiles, with the usual det verify, a copy in
`data/ait/port`, the owner's upload rule), ladder only after the ladder row of the matrix passes.

## 8. Risks and open questions

- **Our own policy in the race.** The race assumes we keep attacking at our rate after the follow-up; the
  search's plans are better than that average. This only biases both sides of a comparison equally between
  plans, but it should be checked in phase 0 (calibration of P(win), not only ranking).
- **Kiting geometry.** The engagement-distance rule (the longer reach holds its distance) is a simplification;
  the observed distance corrects it after two turns. The clone matrix row is where this shows.
- **Draw value on the ladder.** In the tournament a draw is half a win. On the ladder a draw costs talent; the
  value of a draw there is the owner's call before phase 4 (0.5, or the expected talent of a draw).
- **Summons and team modes.** The race is written for 1v1; bulbs, the pepper and allies enter as extra rows of
  rates on their side. FFA and squads keep the value model until the race is extended and tested there.
- **What gets removed.** Under `RACE_EVAL` the corrections in section 3 are off. If an A/B needs one back, that is
  a sign the race misses a mechanic, to be fixed in the race, not by re-adding a weight.
