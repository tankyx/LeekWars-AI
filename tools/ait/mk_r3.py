"""mk_r3.py <base file (ait_r2f lineage)> <out file> [NAME=value ...]: kit fixes found on AI tournament round 3.

Measured on the 13 saved fights of warm-up 1 (2026-11-25): a b_laser shot deals 251 and HEALS ITS TARGET for 155 (its
heal effect lands on whatever the beam hits), and the enhanced lightninger gives its caster a flat 100 a shot.
The simulator gave every heal effect to the caster and did not know the flat heal, so the b_laser looked like the best
item of the kit (4.5 casts per 10 turns for us, 0.6 for the fight winners) and the lightninger was underrated.
  HEAL_TARGET  a heal among the effects that land on the target heals the target (net damage = damage - heal);
               such items are also left out of the leftover-TP attacks.
  RAW_HEAL     effect 57 (flat heal, no wisdom) is applied to the caster (or to the target when it lands there).
Switches: HEAL_TARGET=True RAW_HEAL=True"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(HEAL_TARGET='True', RAW_HEAL='True')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("def apply_item(it, C, T, S, f=1.0):\n",
    "E_RAW_HEAL = 57\n"
    "HEAL_TARGET = %(HEAL_TARGET)s     # a heal that lands on the target heals the target, not the caster (b_laser)\n"
    "RAW_HEAL = %(RAW_HEAL)s        # flat heal effects are simulated (enhanced lightninger: 100 on its caster a shot)\n\n\n"
    "def apply_item(it, C, T, S, f=1.0):\n" % sw)
rep("""        elif t == E_HEAL:
            h = a * (1 + max(0, cur['wisdom']) / 100.0) * cf
            if turns > 0:
                g_add(C, t, h)
            else:
                C['life'] = min(C['max'], C['life'] + h)
""", """        elif t == E_HEAL:
            h = a * (1 + max(0, cur['wisdom']) / 100.0) * cf
            if HEAL_TARGET and T is not C and not on_caster:
                # the heal is the target's: after the damage, up to its missing life (lasting heals left out)
                if turns <= 0 and T['life'] > 0 and not T.get('unheal') and not T.get('invincible'):
                    g = min(h, max(0.0, T['max'] - T['life']))
                    T['life'] += g; dealt -= g
            elif turns > 0:
                g_add(C, t, h)
            else:
                C['life'] = min(C['max'], C['life'] + h)
        elif t == E_RAW_HEAL and RAW_HEAL:
            h = (a / f if scaled else a) * cf
            if T is C or on_caster:
                C['life'] = min(C['max'], C['life'] + h)
            elif T['life'] > 0 and not T.get('unheal') and not T.get('invincible'):
                g = min(h, max(0.0, T['max'] - T['life']))
                T['life'] += g; dealt -= g
""")
rep("        self.fx_self = [x for x, g in zip(self.fx, tg) if x[4] or ((g & T_CASTER) and (g & T_LEEK))]\n",
    "        self.fx_self = [x for x, g in zip(self.fx, tg) if x[4] or ((g & T_CASTER) and (g & T_LEEK))]\n"
    "        self.heals_target = HEAL_TARGET and any(x[0] == E_HEAL and not x[4] for x in self.fx_leek)\n")
rep("    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si], key=lambda i: -i.cost)\n",
    "    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si and not i.heals_target], key=lambda i: -i.cost)\n")
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
