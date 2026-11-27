"""mk_self.py <base file (ait_r2f lineage)> <out file> [NAME=value ...]: self chips cast in the order that pays.

Round 3 warm-up 1 + 10 official tests (23 real fights): leeks placed 1-3 gain 379 life from elevation (78% cast it with
knowledge on: +250 wisdom doubles it), we gain 225 (4%): the planner put elevation in front of every turn-1 plan and
listed self chips in kit / cost order. Their most common first turns: solidification > armor > fortress and
knowledge > elevation > fortress. SELF_ORDER=True:
  - a wisdom buff goes in front of the heal / vitality prefix, a resistance buff in front of the shield prefix, and a
    [wisdom buff, vitality chip] prefix exists while the vitality chip is unused;
  - pure self plans: resistance buff + every shield; wisdom buff + vitality + best shield; wisdom buff + heals; the
    old cheapest-first fill with the stat buffs first;
  - the turn-1 rule "vitality chip in front of every plan" only stays when the kit has no ready wisdom buff;
  - leftover TP: stat buffs first, and no vitality cast without the wisdom buff on before turn SELF_VIT_BY.
Switches: SELF_ORDER=True SELF_VIT_BY=4"""
import sys, ast
src = open(sys.argv[1]).read()
sw = dict(SELF_ORDER='True', SELF_VIT_BY='4')
for a in sys.argv[3:]:
    k, v = a.split('='); assert k in sw, k; sw[k] = v


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a[:80])
    src = src.replace(a, b)


rep("def useful_now(it, A, B, cx, leftover=False, cell=None):\n",
    '''SELF_ORDER = %(SELF_ORDER)s      # stat buffs before the chips they scale (knowledge > elevation / heals, solidification > shields)
SELF_VIT_BY = %(SELF_VIT_BY)s        # leftover TP: before this turn, no vitality chip without the wisdom buff on (when the kit has one)
AMP_WIS = {E_BUFF_WIS, E_RAW_WIS}
AMP_RES = {E_BUFF_RES, E_RAW_RES}


def amp_first(its):
    """Stable order: wisdom / resistance buffs first."""
    return [it for it in its if it.types & (AMP_WIS | AMP_RES)] + [it for it in its if not (it.types & (AMP_WIS | AMP_RES))]


def fill_self(order, tp):
    """Use steps for the items of `order` that fit in `tp`, in that order, each once."""
    st = []
    for it in order:
        if it.cost <= tp and all(s_ is not it for s_ in st):
            st.append(it); tp -= it.cost
    return st


def useful_now(it, A, B, cx, leftover=False, cell=None):
''' % sw)
rep('''    if best_heal:
        prefixes.append([('use', it, cell0) for it in best_heal])
        if buffs:
            prefixes.append([('use', it, cell0) for it in best_heal + buffs])
    if shields:
        prefixes.append([('use', it, cell0) for it in shields[:2]])
''', '''    wis_amp = [it for it in selfish if it.types & AMP_WIS][:1] if SELF_ORDER else []
    res_amp = [it for it in selfish if it.types & AMP_RES][:1] if SELF_ORDER else []
    vit1 = [it for it in selfish if E_VITALITY in it.types][:1] if SELF_ORDER else []
    if best_heal:
        prefixes.append([('use', it, cell0) for it in ([x for x in wis_amp if x not in best_heal] + best_heal)])
        if buffs:
            prefixes.append([('use', it, cell0) for it in best_heal + buffs])
    if wis_amp and vit1 and vit1 != best_heal:
        prefixes.append([('use', it, cell0) for it in wis_amp + vit1])
    if shields:
        sh = [it for it in shields if it not in res_amp]
        prefixes.append([('use', it, cell0) for it in ((res_amp + sh[:1]) if res_amp else sh[:2])])
''')
rep('''            for it in sorted(sel, key=lambda i: i.cost):
                if it.cost <= tp:
                    st.append(('use', it, cell0)); tp -= it.cost
            add(st, 'self')
    add([], 'none')
    if t == 1:
        vit = [it for it in ready_self if E_VITALITY in it.types]
''', '''            for it in (amp_first(sorted(sel, key=lambda i: i.cost)) if SELF_ORDER else sorted(sel, key=lambda i: i.cost)):
                if it.cost <= tp:
                    st.append(('use', it, cell0)); tp -= it.cost
            add(st, 'self')
    if SELF_ORDER and selfish:
        sh = [it for it in shields if it not in res_amp]
        hl = sorted([it for it in heals if it not in vit1], key=lambda i: -sum(avg(e) for e in i.effects if e[0] == E_HEAL))
        for theme in (res_amp + sh + wis_amp + vit1 + hl,            # solidification > shields
                      wis_amp + vit1 + sh[:1] + hl + res_amp,       # knowledge > elevation > best shield
                      wis_amp + hl + vit1 + sh,                     # knowledge > heals
                      res_amp + sh[:1] + wis_amp + vit1 + hl):      # solidification > shield > knowledge
            st = fill_self(theme, tp0)
            if st:
                add([('use', it, cell0) for it in st], 'self')
    add([], 'none')
    if t == 1 and not (SELF_ORDER and wis_amp):
        vit = [it for it in ready_self if E_VITALITY in it.types]
''')
rep('''    for it in [i for i in items if i.self_cast and not i.special]:
        if not it.fx_self:
            continue                    # lands on summons only
''', '''    kit_wis = SELF_ORDER and any(i.types & AMP_WIS for i in items if i.self_cast)
    for it in (amp_first([i for i in items if i.self_cast and not i.special]) if SELF_ORDER else [i for i in items if i.self_cast and not i.special]):
        if not it.fx_self:
            continue                    # lands on summons only
        if kit_wis and E_VITALITY in it.types and Fight.turn < SELF_VIT_BY:
            try:
                if not any(f.type in AMP_WIS for f in (m.effects or [])):
                    continue            # wait for a turn with the wisdom buff on: it doubles the life gained
            except Exception:
                pass
''')
ast.parse(src)
open(sys.argv[2], 'w').write(src)
print('wrote', sys.argv[2], len(src), sw)
