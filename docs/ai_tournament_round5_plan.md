# AI tournament round 5: leek profiles and planned changes (2026-11-27)

Round 5 (tournament id 11, mode 2) is **4 v 4 with one AI per side**: our file plays all four leeks, the enemy side
plays the same four builds. Level 300, 129 entrants.

| Night | Freeze (UTC) | File |
|---|---|---|
| Warm-up 1 | 09:00 11-27 | r5a (round 4 official file, unchanged) |
| Warm-up 2 | 14:00 11-27 | |
| Warm-up 3 | 19:00 11-27 | |
| Official | 05:00 11-28 | |

Sources:
- Template: `data/ait/get_11_tpl.json`. The item data is unchanged since our cached copy (`data/ait/data_all.json`).
- Local check: `tools/kit_audit.py --template data/ait/get_11_tpl.json --ai V10/ab/ait_r5a.py --fights 6` gives
  `data/ait/r5/audit_r5a.txt`.
  - 6 local 4 v 4 fights.
  - The fights averaged **51 turns**: long, heal-heavy fights, where draws are a risk.
  - No AI errors.

"Uses/f" = casts per fight in that local check.

Stat multipliers below are 1 + stat/100. For example, WIS 339 multiplies heals by 4.39.

## Team picture

Both sides field the same team:

- **One poisoner (build 0).**
- **One science bruiser (build 1).**
- **Two healers (builds 2 and 3).**

Healing on the team:

- Three of the four builds carry the **explorer rifle**, a ranged heal on anyone (78 heal, range 7-9, 7 TP, 2 shots a turn).
- Builds 2 and 3 also carry the b_laser.
- Ally heal chips: therapy, remission, serum, antidote, elevation, loam.

Fights are long because both teams out-heal the damage.

What can break a draw:

- **Poison** (build 0): covid, plague, arsenic.
- **Nova damage** (build 1): quantum rifle, desintegration. Nova damage removes max life, and no heal restores it.
  The one exception is transmutation, which only build 1 carries.

## Build 0: poisoner (MAG 214, STR 116, life 1,493, TP 20, MP 7, RES 78)

**Role:** main damage over time and control.

Weapons:
- revoked_m_laser: poison line, range 5-12.
- gazor: poison area, range 2-7.
- katana: 77 damage, plus a TP shackle.
- lightninger: 99 damage area, range 6-10.

Chips:
- Poisons: covid (69 x 3.14 = ~217 a turn for 7 turns, spreads), plague, arsenic.
- Shackles: fracture (STR), soporific (TP), ball_and_chain (MP), slow_down (MP), crushing (AGI), brainwashing (WIS).
- Damage: plasma.
- Buff: wizardry (+150 MAG).
- Movement: grapple, boxing_glove.

What the local check shows:

| Use | Items |
|---|---|
| Used | slow_down 10.8 uses/f, wizardry 4.1, fracture 3.8, lightninger 3.6, katana 3.3, arsenic 2.9, soporific 2.9, grapple 2.1, covid 1.8, plague 1.3 |
| Rare | the poison weapons: gazor 0.3, revoked_m_laser 0.2 |
| Never | **brainwashing**, crushing, boxing_glove |

Brainwashing is a WIS shackle: about 100 WIS off for 2 turns at MAG 214. Against the enemy healer (WIS 339) that cuts
its heals by about 23%. Our simulator does not model WIS shackles, so it is valued at 0. Crushing (an AGI shackle) is
worthless here: the enemies have AGI 0-74.

Risk: covid spreads (propagation 2) to any entity next to an infected one, our own leeks included. Our four leeks fight
in a group now. The covid fix (`tools/mk_covid.py`) exists only in Payou's ladder file, not in the tournament file.

## Build 1: science bruiser (SCI 130, WIS 90, STR 60, life 1,777, TP 20, MP 7, RES 0)

**Role:** nova damage (the draw breaker) and melee burst.

Weapons:
- explorer_rifle: heal 78 x 1.9 = ~148 a shot, range 7-9.
- electrisor: 70 damage area, range 7.
- heavy_sword: 156 damage plus 60 vulnerability, 15 TP.
- quantum_rifle: 68 damage + 68 nova, with life steal.

Chips:
- Nova: desintegration (70 nova), transmutation (heals max life lost to nova).
- Bulbs: tactician_bulb and lightning_bulb, 16 TP each.
- Ally buffs: bark (+RES), collar (+WIS), doping (+STR), fertilizer (bulbs only).
- Self buffs: rage (+TP), seven_league_boots (+MP), reflexes (+AGI).
- Heal: therapy.

What the local check shows:

| Use | Items |
|---|---|
| Used | quantum_rifle 19.8 uses/f, reflexes 15.3, electrisor 8.8, therapy 4.5, desintegration 2.9, heavy_sword 2.0 |
| Never | **explorer_rifle**, **both bulbs**, bark, collar, doping, fertilizer, rage, seven_league_boots |
| Wasted | **transmutation** 1.3 uses/f, no effect in 100% of casts |

Why these fail:

- **Transmutation:** the support step values it at 0.8 x amount x SCI however much max life the ally has lost to nova,
  so it casts on full-life allies.
- **The bulbs:** the tournament summon list (`SUMMON_CHIPS`) holds only fire, iced and rocky bulbs.
  - Lightning bulb: 400-600 life, shock, flash, lightning, steroid. These are attack chips that `bulb_ai` already plays.
  - Tactician bulb: teleportation, inversion, jump, covetousness, grapple, boxing glove. These are positioning chips,
    which `bulb_ai` does not play.
- **Ally buffs** (bark, collar, doping): these effect types are not in the support step's `SUP_TYPES`.
- **rage, seven_league_boots:** +1 TP or MP for 3 turns at 4 TP is close to break-even, so leaving them is fine.

## Build 2: light healer (WIS 164, AGI 74, SCI 72, MAG 66, life 1,417, TP 22, MP 7, RES 54)

**Role:** heal and support, plus melee chip damage.

Weapons:
- explorer_rifle: heal ~206 a shot.
- b_laser: damage + heal line.
- katana.
- sword: stacking shield.

Chips:
- Heals: serum, remission, antidote, elevation (+80 max life once).
- Ally max life: loam.
- Buffs: knowledge (+250 WIS for 2 turns), reflexes.
- Others: teleportation, bramble (damage return), brainwashing, fracture.

What the local check shows:

| Use | Items |
|---|---|
| Used | katana 30.6 uses/f, sword 26.7, fracture 13.3, reflexes 12.6, b_laser 11.2, remission 10.6, serum 8.6, loam 8.2, knowledge 7.8 |
| Never | **explorer_rifle**, brainwashing |

The b_laser hits allies for 10 per use, against 70 heal. That is a net gain, so it is fine.

## Build 3: main healer / tank (WIS 339, RES 180, life 1,921, TP 18, MP 6)

**Role:** the team's big healer and shielder.

Weapons:
- explorer_rifle: heal 78 x 4.39 = **~342 a shot, 2 shots = ~685 a turn for 14 TP**, about 1,075 a turn after knowledge.
- b_laser.
- sword.
- j_laser: 25 vulnerability + steals 25 shield, line range 5-11, no damage.

Chips:
- Heals: serum, therapy, antidote, elevation.
- Ally max life: loam.
- Shields: dome (ally area shield), armor, solidification (+180 RES).
- Buff: knowledge.
- Others: teleportation, inversion, grapple, tactician_bulb.

What the local check shows:

| Use | Items |
|---|---|
| Used | sword 38.1 uses/f, loam 16.3, j_laser 12.0, knowledge 10.5, armor 9.8, solidification 9.8, serum 9.4, b_laser 8.6 |
| Never | **explorer_rifle** (the strongest heal of the team), tactician_bulb |
| Wasted | **dome** 2.8 uses/f, no effect in 74% (no ally inside its area when cast) |

The sword is this build's most-used item.

## Planned changes, by expected value

### Warm-up 1 (r5a) changed the order

Result: 16 wins, 0 draws, 4 losses, score 0.800, 23rd of 118. Three teams won all 20 fights. 14.9% of the night's
fights were draws. Fights lasted 13-54 turns, about 22 on average, not the 51 of the local check. Mode 2 has no
turrets. Data: `data/ait/r5n1`, 13 saved fights; `tools/ait/r5_stats.py <results> r5a=data/ait/r5n1/f --items`.

We beat every team ranked 36th or lower without losing a leek. We lost both fights against top-12 teams (FdHP, baali):
all four of our leeks died, and we killed 1 and 0.

- **Lightning bulbs.**
  - Top teams summon 3 a fight. In 13 fights, enemy lightning bulbs dealt **9,342** damage to us. We summoned none.
  - In the loss to FdHP, three bulbs dealt 7,368, more than their four leeks together (6,646). They cast shock 67
    times and lightning 15 times.
- **Poison weapons.** In the loss to baali, we took **8,258** poison damage. Their poisoner cast revoked_m_laser 11
  times, soporific 10, arsenic 9, plague 4, gazor 4. Ours casts revoked_m_laser 0.8 times a fight; the top teams'
  poisoners 6.5.
  - Per shot, revoked_m_laser poisons about 345 over 2 turns (55 x 3.14 x 2, line); lightninger deals about 223
    direct (103 x 2.16).
  - Our planner picks the lightninger (8.3 a fight). It probably discounts poison against enemies who carry antidote,
    which builds 2 and 3 do.
- **Build 1 buffs.** Top build-1 leeks cast rage 5.5-9 and seven_league_boots 6-9 times a fight. We cast neither.
  They also use the explorer rifle (3-6 a fight) and the heavy sword (5).
- **Damage taken per fight:**

  | | Us | Top 20 |
  |---|---|---|
  | Direct | 5,203 | 3,810 |
  | Poison | 2,455 | 1,040 |

  But we deal more nova damage than they do: 1,976 against 556.

Revised order:

1. **Lightning bulb summon** (build 1).
2. **Kill enemy bulbs**: weight them by the damage they deal, not as 0.3 of a leek.
3. **Poison weapons** on build 0: check the antidote discount.
4. **Explorer rifle** ally heal.
5. **Rage + seven_league_boots** on build 1.

Then transmutation, dome and brainwashing (items 2, 5 and 4 of the list below). Covid on our own leeks is not
measurable from the action log: poison has no caster. It is low priority.

Each change gets judged on per-build hard stats from real fights: ally heal, damage on leeks, nova damage, damage
taken, deaths, draws. Win ratio is not the judge. Round 4 showed the local and server 4 v 4 rigs can get the sign
wrong, so the real nights are the judge.

1. **Explorer rifle as an ally heal.**
   - What: the support step only takes chips, and `blaser_support` only takes laser lines. Add single-target heal
     weapons, valued like heal chips: min(heal x WIS, missing life) x danger.
     - Count the weapon switch (1 TP).
     - Allow a step to a cell within range 7-9 of the hurt ally.
     - Never fire it on an enemy.
   - Gain: up to ~685 heal a turn on build 3 (about 1,075 after knowledge), ~410 on build 2, ~300 on build 1.
2. **Transmutation only where nova damage was taken.**
   - What: cap its value at the max life the ally has lost to nova, and aim it at the ally who lost the most.
   - Needs: a way to read that lost max life from the Python API (to check on the server).
   - Gain: saves 8 TP a cast now wasted, and undoes the enemy's draw breaker.
3. **Lightning bulb.**
   - What: add `lightning_bulb` to `SUMMON_CHIPS` (`bulb_ai` plays its chips).
   - Trade-off: 16 of 20 TP, once every 6 turns, for a 500-life body that draws fire and adds about 70 damage a turn.
     Test with hard stats before keeping it.
   - Leave the tactician bulb out: its chips are positioning chips, which `bulb_ai` does not play.
4. **Brainwashing.**
   - What: value the WIS shackle as the enemy heal it removes over its 2 turns.
   - Targets: the enemy build 3 (WIS 339) first, then build 2.
5. **Dome.**
   - What: cast it only when at least 2 allies stand inside its area, or with allies stepping in. Today 74% of casts
     are wasted, at 9 TP each.
6. **Ally buffs in the support step.**
   - Collar (+WIS) on our healer before its heals.
   - Bark (+RES) on the most threatened ally.
   - Doping (+STR) is low value (STR 60-116 on our side).
7. **Covid on our own leeks.**
   - What: check the warm-up fights for covid damage on our side. If it shows, port the spread guard from `mk_covid`
     (no cast where the spread reaches our leeks).
8. **Draws.**
   - What: measure the draw rate in the warm-ups. If it is high, raise the value of nova damage and poison late in
     the fight, when heals cancel direct damage.

Not planned:
- boxing_glove and inversion: no model for pushes or swaps.
- crushing: worthless against these builds.
- rage and seven_league_boots: near break-even.
- tactician bulb: positioning chips only.

Order of work: build 1 + 2 + 5 as one file, then 3 and 4 as separate switches. Check the warm-up 1 hard stats first.
In particular:
- the explorer rifle and transmutation numbers in real fights;
- covid on our side;
- the draw rate;
- whether mode 2 has turrets.
