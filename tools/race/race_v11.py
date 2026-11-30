"""race_v11.py: the race judge tried in V11 on 2026-11-30 (v1-v7), kept for the offline harness. Not in the AI:
the life lead ranked outcomes better (docs/v11_race_eval_design.md)."""
from race_v11_prelude import *  # noqa

TEAM_ROUNDS = 30


_RKIT = {}
_BUFF_T = {E_BUFF_STR, E_RAW_STR, E_RAW_MAG, E_RAW_SCI, E_RAW_POW, E_BUFF_WIS, E_RAW_WIS}


def _kit_at(S, st):
    """What S's kit does per turn at stats `st` (strength, magic, science, wisdom, resistance), from the item effects,
    cached per entity, turn and stats: (direct, hits, poison, nova, heal, abs shield, rel shield %, shield turns, buff
    turns). Attack = the best single item used as often as TP / max uses allow (as kit_of); heal = the best heal item;
    shield / buff turns = the longest such effect in the kit (how long what is on the leek now lasts)."""
    k = (S.get('id'), Fight.turn, st)
    v = _RKIT.get(k)
    if v is not None:
        return v
    tp = max(1, S.get('tp', 10))
    ms = 1 + max(0, st[0]) / 100.0; mm = 1 + max(0, st[1]) / 100.0; mn = 1 + max(0, st[2]) / 100.0
    mw = 1 + max(0, st[3]) / 100.0; mr = 1 + max(0, st[4]) / 100.0
    att = (0.0, 0, 0.0, 0.0); best = 0.0; heal = 0.0; sab = 0.0; srel = 0.0; sht = 1; bt = 1; hf = 0.0
    for it in S.get('items') or []:
        if it.cost <= 0:
            continue
        uses = min(it.max_uses, tp // it.cost)
        if uses <= 0:
            continue
        d = p = n = h = ab = rl = 0.0; sl = 1
        for e in it.effects:
            t = e[0]
            if t == E_DAMAGE:
                d += avg(e) * ms
            elif t == E_POISON:
                p += avg(e) * max(1, e[3] or 1) * mm
            elif t == E_NOVA:
                n += avg(e) * mn
            elif t == E_HEAL and not it.weapon:
                h += avg(e) * mw           # instant, or one tick of a heal over time (per turn while it runs)
            elif t == E_ABS_SHIELD:
                ab += avg(e) * mr; sl = max(sl, e[3] or 1)
            elif t == E_REL_SHIELD:
                rl += avg(e) * mr; sl = max(sl, e[3] or 1)
            elif t in _BUFF_T:
                bt = max(bt, e[3] or 1)
        # a chip with a cooldown fires once every `cooldown` turns: its per-turn share, not a cast every turn
        rate = (1.0 / it.cooldown) if (not it.weapon and it.cooldown > 0) else float(uses)
        if it.offensive and not it.special and (d + p + n) * rate > best:
            best = (d + p + n) * rate; att = (d * rate, rate if d > 0 else 0, p * rate, n * rate)
        if h > 0:
            ht_ = h * min(1, uses) / float(it.cooldown) if it.cooldown > 0 else h * uses
            if ht_ > heal:
                # the TP that heal takes from a turn (averaged over its cooldown): a turn spent healing attacks less
                heal = ht_; hf = min(1.0, it.cost * (1.0 / it.cooldown if it.cooldown > 0 else uses) / float(tp))
        if (ab > 0 or rl > 0) and not it.weapon:
            cov = min(1.0, sl / float(it.cooldown)) if it.cooldown > 0 else 1.0
            sab += ab * cov; srel += rl * cov; sht = max(sht, sl)
    v = _RKIT[k] = (att[0], att[1], att[2], att[3], heal, sab, srel, sht, bt, hf)
    return v


def race_duel(a, b):
    """race_value for two single leeks, written on scalars (the common case; the general loop costs wall time the
    watchdog counts). Same rounds, same order, same value as race_value([[a], [b]])."""
    la = max(0.0, a[0]); lb = max(0.0, b[0]); ma = a[1]; mb = b[1]
    Ma = a[1] or 1.0; Mb = b[1] or 1.0
    acc = (la / Ma - lb / Mb); n_acc = 1; pa = pb = None
    for rnd in range(TEAM_ROUNDS):
        if la <= 0 or lb <= 0:
            break
        ba = rnd < a[16]; bb = rnd < b[16]          # buffed output while the buffs on the leek last
        ad, ap, an_, ah = (a[12], a[13], a[14], a[15]) if ba else (a[2], a[4], a[5], a[6])
        bd, bp, bn, bh = (b[12], b[13], b[14], b[15]) if bb else (b[2], b[4], b[5], b[6])
        if ah > 0 and la < ma:                        # hurt: it heals this round with part of its TP
            f = 1.0 - a[17]; ad *= f; ap *= f; an_ *= f
        if bh > 0 and lb < mb:
            f = 1.0 - b[17]; bd *= f; bp *= f; bn *= f
        ha = ad + ap + an_ > 0; hb = bd + bp + bn > 0
        if not ha and not hb:
            break
        if ha:
            rel = min(100.0, b[8] if rnd < b[9] else 0.0) / 100.0; ab = b[7] if rnd < b[9] else 0.0
            lb -= max(0.0, ad * (1 - rel) - ab * a[3]) + ap
            if an_ > 0:
                mb -= min(an_, max(0.0, mb - max(0.0, lb)))
        if hb:
            rel = min(100.0, a[8] if rnd < a[9] else 0.0) / 100.0; ab = a[7] if rnd < a[9] else 0.0
            la -= max(0.0, bd * (1 - rel) - ab * b[3]) + bp
            if bn > 0:
                ma -= min(bn, max(0.0, ma - max(0.0, la)))
        if la > 0 and ah > 0:
            g = min(ah, ma - la)
            if g > 0: la += g
        if lb > 0 and bh > 0:
            g = min(bh, mb - lb)
            if g > 0: lb += g
        acc += max(0.0, la) / Ma - max(0.0, lb) / Mb; n_acc += 1
        if la == pa and lb == pb:
            break
        pa = la; pb = lb
    acc += (max(0.0, la) / Ma - max(0.0, lb) / Mb) * (TEAM_ROUNDS + 1 - n_acc)
    return 0.5 + 0.5 * acc / (TEAM_ROUNDS + 1)


def race_value(teams):
    """teams: [leek rows] per team, team 0 = us. A row: [life (queued poison off), max life, direct / turn, hits / turn,
    poison / turn, nova / turn, heal / turn, abs shield now, rel shield % now, turns those last, (kit abs / turn,
    kit rel % / turn: not used - assuming future shield casts stalled round 13, see docs)]. Each round every team hits the weakest leek of the other teams: direct damage through that
    leek's shields (relative %, then absolute per hit), poison in full, nova off its max life; then each team heals its
    most-hurt leek (capped at its max). A dead leek neither hits nor heals. Value = 0.5 + half the average, over the
    race (now included), of our life share minus the best other team's: the present lead counts even when heals would
    refill everyone, a kill keeps paying for every round after it."""
    L = [[max(0.0, x[0]) for x in t] for t in teams]
    MX = [[x[1] for x in t] for t in teams]
    M = [sum(x[1] for x in t) or 1.0 for t in teams]
    nt = len(teams)

    def lead():
        sh = [sum(max(0.0, l) for l in L[ti]) / M[ti] for ti in range(nt)]
        return sh[0] - max(sh[1:] or [0.0])
    acc = lead(); n_acc = 1             # the lead now counts: a heal-out race must not erase the present
    prev = None
    for rnd in range(TEAM_ROUNDS):
        alive_t = [ti for ti in range(nt) if any(l > 0 for l in L[ti])]
        if len(alive_t) < 2:
            break
        hits = []
        for ti in alive_t:
            tm = teams[ti]; al = [i for i in range(len(L[ti])) if L[ti][i] > 0]
            bf = [rnd < tm[i][16] for i in al]        # buffed output while the buffs on the leek last
            # a hurt leek with a heal heals this round with part of its TP: it attacks with the rest
            hf = [1.0 - tm[i][17] if ((tm[i][15] if b_ else tm[i][6]) > 0 and L[ti][i] < MX[ti][i]) else 1.0
                  for i, b_ in zip(al, bf)]
            d = sum((tm[i][12] if b_ else tm[i][2]) * f for i, b_, f in zip(al, bf, hf)); h = sum(tm[i][3] for i in al)
            p = sum((tm[i][13] if b_ else tm[i][4]) * f for i, b_, f in zip(al, bf, hf))
            n = sum((tm[i][14] if b_ else tm[i][5]) * f for i, b_, f in zip(al, bf, hf))
            if d + p + n > 0:
                foes = [(L[tj][i], (tj - ti) % nt, tj, i) for tj in alive_t if tj != ti for i in range(len(L[tj])) if L[tj][i] > 0]
                foes.sort()               # weakest first; on a tie the next team in turn order, not always us
                hits.append((d, h, p, n, foes))
        if not hits:
            break
        for d, h, p, n, foes in hits:     # simultaneous: targets chosen at the start of the round
            for _, _, tj, i in foes:
                if L[tj][i] <= 0:
                    continue
                x = teams[tj][i]
                now = rnd < x[9]
                rel = min(100.0, x[8] if now else 0.0) / 100.0      # the shields on the board, for their duration;
                ab = x[7] if now else 0.0                            # casting more is the search's call, not assumed
                dd = max(0.0, d * (1 - rel) - ab * h)
                L[tj][i] -= dd + p
                if n > 0:                  # nova burns max life, only the missing part (engine: min(n, max - life))
                    MX[tj][i] -= min(n, max(0.0, MX[tj][i] - max(0.0, L[tj][i])))
                break                      # the whole team's output on one leek a round (overkill is lost)
        for ti in range(nt):
            alive = [i for i in range(len(L[ti])) if L[ti][i] > 0]
            heal = sum(teams[ti][i][15] if rnd < teams[ti][i][16] else teams[ti][i][6] for i in alive)
            for i in sorted(alive, key=lambda j: L[ti][j] / max(1.0, MX[ti][j])):
                if heal <= 0: break
                g = min(heal, MX[ti][i] - L[ti][i])
                if g > 0:
                    L[ti][i] += g; heal -= g
        ld = lead(); acc += ld; n_acc += 1
        snap = [l[:] for l in L]
        if snap == prev:
            break                          # steady state (heals refill what lands): the rest repeats this lead
        prev = snap
    last = lead()
    acc += last * (TEAM_ROUNDS + 1 - n_acc)    # a race decided early keeps its final lead for the rest
    return 0.5 + 0.5 * acc / (TEAM_ROUNDS + 1)


