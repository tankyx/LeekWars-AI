#!/usr/bin/env python3
"""PoC: recover a fight's random seed from within an AI, then predict critical strikes.

Background (LeekWars generator, v3.01 / commit 2a432b3)
------------------------------------------------------
Two independent RNGs are created from the SAME fight seed:

1. The *state* RNG (`com.leekwars.generator.state.State#randomGenerator`) decides
   critical hits:

       // State.java:1366
       public boolean generateCritical(Entity caster) {
           return getRandom().getDouble() < ((double) caster.getAgility() / 1000);
       }

   Its `getDouble()` is a hand-rolled 64-bit LCG:

       n = n * 1103515245 + 12345;               // Java long overflow
       long r = (n / 65536) % 32768 + 32768;
       return (double) r / 65536.0;

   Every attack also consumes one more state draw for its damage "jet"
   (Attack.java:181), so each attack = 1 crit draw + 1 jet draw.

2. The *AI* RNG (`leekscript.runner.AI#randomGenerator`) is a plain
   `java.util.Random`, seeded with the SAME seed:

       // Fight.java:178
       ((EntityAI) ai).getRandom().seed(state.getSeed());

   LeekScript exposes it as `rand()` / `randInt(a,b)`.

Because `java.util.Random` is a well-known 48-bit LCG, an AI can call
`randInt(0, 2147483647)` twice, recover the 48-bit internal state with a
2**17 search, invert `setSeed()` (XOR 0x5DEECE66D) to get the fight seed,
and from there replay the state LCG to know every crit/damage roll in
advance.

This script reproduces both RNGs bit-for-bit (validated against OpenJDK 25)
and demonstrates the recovery + prediction. It touches no server state.
"""

import sys

MASK48 = (1 << 48) - 1
MASK64 = (1 << 64) - 1
MULT = 0x5DEECE66D
ADD = 0xB


# --------------------------------------------------------------------------
# java.util.Random, exact
# --------------------------------------------------------------------------
class JavaRandom:
    def __init__(self, seed):
        self.state = (seed ^ MULT) & MASK48

    def next(self, bits):
        self.state = (self.state * MULT + ADD) & MASK48
        return self.state >> (48 - bits)

    def next_double(self):
        return ((self.next(26) << 27) + self.next(27)) / float(1 << 53)

    def next_int(self, bound):
        # java.util.Random#nextInt(int), including rejection for non powers of 2
        if bound <= 0:
            raise ValueError("bound must be positive")
        if (bound & -bound) == bound:
            return (bound * self.next(31)) >> 31
        while True:
            bits = self.next(31)
            val = bits % bound
            if bits - val + (bound - 1) >= 0:
                return val


def recover_seed_from_next31(o1, o2):
    """Recover the seed from two consecutive `randInt(0, 2**31-1)` outputs.

    Each output is `next(31)` = top 31 bits of the 48-bit state, so the low
    17 bits are unknown. Brute-force one output's 17 unknown bits and check
    the next. Expected cost: 2**17 iterations (~131k) -> cheap in LeekScript.
    """
    inv_mult = pow(MULT, -1, 1 << 48)
    for k1 in range(1 << 17):
        s1 = (o1 << 17) | k1
        s2 = (s1 * MULT + ADD) & MASK48
        if (s2 >> 17) == o2:
            s0 = ((s1 - ADD) * inv_mult) & MASK48
            return s0 ^ MULT
    return None


def recover_seed_from_double(d):
    """Alternative: recover the seed from a single `rand()` (nextDouble())."""
    n = int(round(d * (1 << 53)))
    hi26 = n >> 27
    lo27 = n & ((1 << 27) - 1)
    inv_mult = pow(MULT, -1, 1 << 48)
    base = lo27 << 21
    for m in range(1 << 21):
        s2 = base + m
        s1 = ((s2 - ADD) * inv_mult) & MASK48
        if (s1 >> 22) == hi26:
            s0 = ((s1 - ADD) * inv_mult) & MASK48
            return s0 ^ MULT
    return None


# --------------------------------------------------------------------------
# com.leekwars.generator.state.State LCG, exact (incl. Java sign semantics)
# --------------------------------------------------------------------------
def _to_signed64(x):
    x &= MASK64
    return x - (1 << 64) if x >> 63 else x


def _java_div(a, b):
    q = abs(a) // b
    return -q if a < 0 else q


class StateRandom:
    def __init__(self, seed):
        self.n = seed

    def get_double(self):
        self.n = _to_signed64(self.n * 1103515245 + 12345)
        q = _java_div(self.n, 65536)
        r = q - _java_div(q, 32768) * 32768  # Java % keeps dividend sign
        return (r + 32768) / 65536.0


def crit_sequence(seed, agility, n):
    """Return the first n (crit?, roll) pairs the STATE rng would produce."""
    sr = StateRandom(seed)
    p = agility / 1000.0
    return [(sr.get_double() < p, sr.get_double()) for _ in range(n)]


# --------------------------------------------------------------------------
# Demo
# --------------------------------------------------------------------------
def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 123456789
    agility = int(sys.argv[2]) if len(sys.argv) > 2 else 458  # EdsgerDijkstra

    print(f"fight seed      = {seed}")
    print(f"attacker agility= {agility}  -> crit threshold p = {agility/1000:.3f}\n")

    # --- What the AI can observe: two randInt calls ------------------------
    jr = JavaRandom(seed)
    o1 = jr.next_int(2147483647)
    o2 = jr.next_int(2147483647)
    print(f"observed randInt(0,2^31-1) #1 = {o1}")
    print(f"observed randInt(0,2^31-1) #2 = {o2}")

    rec = recover_seed_from_next31(o1, o2)
    print(f"recovered seed  = {rec}   (match: {rec == seed})\n")

    # --- What the attacker then knows --------------------------------------
    seq = crit_sequence(rec, agility, 12)
    print("first 12 attacks (state RNG), index: crit? roll")
    for i, (c, roll) in enumerate(seq):
        print(f"  attack {i:2d}: crit={str(c):5s} roll(jet)={roll:.4f}")

    n_crit = sum(1 for c, _ in seq if c)
    print(f"\ncrits in next 12 attacks: {n_crit}/12")

    # --- Manipulation: reorder attacks so a crit lands on the top target ----
    # The cursor advances by 2 per attack (crit draw + jet draw). By choosing
    # *when* each attack is executed, the attacker decides which target gets
    # the crit roll. Here we simply show which slots are crits.
    print("\nManipulation: the attacker can spend cheap actions on non-crit slots")
    print("and reserve crit slots for the highest-value target.")
    print("  crit slots among the next 12:", [i for i, (c, _) in enumerate(seq) if c])

    # --- Alternative single-call recovery ----------------------------------
    d = JavaRandom(seed).next_double()
    print(f"\n(alt) recover from one rand(): seed={recover_seed_from_double(d)}")


if __name__ == "__main__":
    main()
