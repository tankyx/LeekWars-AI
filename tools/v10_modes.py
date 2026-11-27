#!/usr/bin/env python3
"""v10_modes.py <variant> <out> [--check]: a ladder V10 file that plays battle royale, war and chest hunts with the AI
tournament code of 2026-11 (owner 2026-11-26: "Go after the chests, start the port") and every other fight as today.

Built from the tournament patch chain (tools/ait/build_r2f.sh -> build_r3.sh -> mk_hunt -> mk_support -> mk_turret
TUR_FORCE=40 -> mk_ff -> mk_chest), with:
  1. every switch the chain added or changed set back to the ladder value (BASE below): with them, the file plays the
     ladder file it replaces (checked by tools/v10_modes_equiv.py: identical action logs on the same seeds);
  2. the small delta between the ladder file and the tournament base (summons, summon-only effects, our summons out
     of our snapshot) behind SUMMONS;
  3. MODES: per fight type (Fight.type: 3 battle royale, 5 war, 6 chest hunt) the tournament values, set once at the
     first turn of such a fight;
  4. the variant's own ladder switches (VARIANTS: main = dep7_main, gt = dep7_gt).
Variants: main (v10.py), gt (v10_gtgabi.py). Payou's file (dep9 covid patch) is not built here yet."""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AIT = os.path.join(ROOT, 'tools', 'ait')

# ladder value of every switch the tournament chain added or changed (dep7_main values for the changed ones)
BASE = dict(HEAL_TARGET='False', RAW_HEAL='False', FF='False', GRAPPLE='False', EXACT_OTHERS='0', SELF_ORDER='False',
            WIDE_ENDS='False', CHIP_AIM='False', MULTI_TARGET='0', FFA_FOCUS='False', TURRET_W='1.0', TUR_LATE='9999',
            TUR_WALK='False', TUR_FORCE='0', SUPPORT='False', AIR_SWING='False', KILL_POW='0', TELE_KILL='False',
            TELE_FLEE='False', HUNT_N='0', INV_ON='False', FFA='False', COLD_FRAC='0.30', WARM_FRAC='0.50',
            JUMP_REACH='False', CHEST_W='0', SUMMONS='False')
# ladder switches of each variant (from dep7_main / dep7_gt)
VARIANTS = {'main': {}, 'gt': dict(LIFE_DMG='True', SUMMON_W='True', BUFF_SYNC='True', REPLY_FULL='True',
                                     REPLY_LOS='True', REPLY_RET_W='0.3', REPLY_CUT='True', END_LOCAL='True')}
VARIANT_BASE = {'payou': 'V10/ab/dep9_payou.py'}      # variants built from their own live file (main / gt: ait_r2a)
VARIANTS['payou'] = {}
MODE_TYPES = (3, 5, 6)      # battle royale, war, chest hunt (--types 1,2,3,5,6 adds farmer and team fights)
# per fight type, on top of MODE_SW: garden team fights (type 2) have a level-100 turret (10,000 life, STR 4,000;
# the test scenarios' turret has 1,000) - its focus is not validated there, so it stays off (support on ours stays)
MODE_TYPE_SW = {2: dict(TURRET_W='1.0', TUR_LATE='9999', TUR_WALK='False', TUR_FORCE='0')}


def run(cmd):
    subprocess.run(cmd, check=True, cwd=ROOT, stdout=subprocess.DEVNULL)


def chain(tmp, base=None):
    """Tournament patch chain on V10/ab/ait_r2a.py. base: a ladder file of its own branch (Payou): the chain's whole
    change (ait_r2a -> chain output) is applied to it as one patch, after the dep7_main -> ait_r2a delta and with its
    plan-scoring loop swapped for the base one (payou_loop puts its own terms back); the hunks whose context differs
    are applied by hand (BASE_FIXES)."""
    subprocess.run(['bash', os.path.join(AIT, 'build_r2f.sh'), tmp + '/r2f.py'], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    subprocess.run(['bash', os.path.join(AIT, 'build_r3.sh'), tmp + '/r3x.py'], check=True, cwd=ROOT,
                   stdout=subprocess.DEVNULL, env=dict(os.environ, BASE=tmp + '/r2f.py'))
    steps = [('mk_hunt', []), ('mk_support', []), ('mk_turret', ['TUR_FORCE=40']), ('mk_ff', []), ('mk_chest', [])]
    cur = tmp + '/r3x.py'
    for k, (s, args) in enumerate(steps):
        out = '%s/c%d.py' % (tmp, k)
        run([sys.executable, os.path.join(AIT, s + '.py'), cur, out] + args)
        cur = out
    if not base:
        return open(cur).read()
    r2a = os.path.join(ROOT, 'V10/ab/ait_r2a.py')
    d1 = subprocess.run(['diff', '-u', os.path.join(ROOT, 'V10/ab/dep7_main.py'), r2a], capture_output=True, text=True).stdout
    d2 = subprocess.run(['diff', '-u', r2a, cur], capture_output=True, text=True).stdout
    open(tmp + '/d1.patch', 'w').write(d1); open(tmp + '/d2.patch', 'w').write(d2)
    b = tmp + '/base.py'
    open(b, 'w').write(open(os.path.join(ROOT, base)).read())
    subprocess.run(['patch', '-s', b, tmp + '/d1.patch'], check=True)
    src = open(b).read(); r = open(r2a).read()
    a0 = "    for _, _, gi, plan, r in order:\n"; a1 = "    return best, evaluated\n"
    src = src[:src.index(a0)] + r[r.index(a0):r.index(a1)] + src[src.index(a1):]
    open(b, 'w').write(src)
    subprocess.run(['patch', '-s', '-F0', b, tmp + '/d2.patch', '-r', tmp + '/d2.rej'], cwd=tmp)   # no fuzz: never misplaced
    src = open(b).read()
    import rej_apply
    if os.path.exists(tmp + '/d2.rej'):
        src, fails = rej_apply.apply_rej(src, open(tmp + '/d2.rej').read())
        left = [g for g in fails if not any(k in ''.join(g[1]) for k in BASE_FIX_COVERS)]
        assert not left, 'unresolved chain changes on %s: %s' % (base, [''.join(g[1] + ['=>'] + g[2])[:160] for g in left])
    open(os.path.join(ROOT, 'data/ait/port/last_base.py'), 'w').write(src)
    rej = open(tmp + '/d2.rej').read() if os.path.exists(tmp + '/d2.rej') else ''
    open(os.path.join(ROOT, 'data/ait/port/last_base.rej'), 'w').write(rej)
    n_rej = rej.count('@@ -')
    done = 0
    for a, c in BASE_FIXES:
        if c in src:
            continue                   # the patch did apply this hunk
        src = rep(src, a, c); done += 1
    print('base %s: %d hunks rejected by patch, %d fixed by hand' % (base, n_rej, done))
    return src


# chain changes the resolver cannot place on Payou's branch (their line itself differs there): applied by hand
BASE_FIX_COVERS = ('    attacks = sorted([i for i in items if i.offensive and not i.special and not i.is_si], key=lambda i: -i.cost)',)
BASE_FIXES = [
    ("not i.is_si and not (COVID_HOLD and i.id in HOLD_IDS)], key=lambda i: -i.cost)\n",
     "not i.is_si and not i.heals_target and not (COVID_HOLD and i.id in HOLD_IDS)], key=lambda i: -i.cost)\n"),
]


def payou_loop(src):
    """Payou (dep9_payou: covid patch tools/mk_covid.py on dep7_payou): mk_wide rewrote the plan-scoring loop, so its
    three terms go back in - ANTI_LAST queued-poison credit, the heal-over-time credit (HOT_W) and the covid terms of
    the leaf (COVID_SPREAD / COV_DIST); the sigb memo key carries who has covid. DEEP_K (off live) is left out."""
    src = rep(src, "        lasting = 0.5 * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n",
              "        d_pf = B1['pf'] - B['pf']\n"
              "        if ANTI_LAST and d_pf > 0 and cx.b_antidote and B1['pf'] >= ANTIDOTE_TRIGGER:\n"
              "            # their antidote is ready and enough is queued for them to spend it: only the next tick lands\n"
              "            d_pf = min(d_pf, 2.0 * max(0.0, B1['groups'].get('poison', 0) - B['groups'].get('poison', 0)))\n"
              "        lasting = 0.5 * d_pf + max(0.0, B1['burn'] - B['burn'])\n")
    src = rep(src, "                           A1.get('used') if READY_ON else None)\n",
              "                           A1.get('used') if READY_ON else None, A1.get('cov') is not None, B1.get('cov') is not None)\n")
    src = rep(src, "        if self_lost > 0:\n            v -= k_aggr * self_lost / a_max\n",
              "        if self_lost > 0:\n            v -= k_aggr * self_lost / a_max\n"
              "        if COVID_SPREAD and COV_DIST:\n"
              "            cvb = B1.get('cov')\n"
              "            pc_ = cov_p(de) if (cvb is not None and B1['life'] > 0) else 0.0\n"
              "            if pc_ > 0 and A1.get('cov') is None:\n"
              "                # ending this near a covid carrier: the expected poison on us, paid like the poison we queue is credited\n"
              "                v -= k_aggr * 0.5 * pc_ * cvb[0] * cov_turns(cx, A1, cvb) / a_max\n"
              "            if A1['pf'] < A['pf']:\n"
              "                # our own poison removed (antidote): credited, less what a carrier this near gives back\n"
              "                v += k_aggr * 0.5 * (A['pf'] - A1['pf']) * (1.0 - pc_) / a_max\n"
              "        if HOT_W:\n"
              "            g1 = A1['groups'].get('heal_ot', 0) - A['groups'].get('heal_ot', 0)\n"
              "            if g1 > 0:             # per-turn heal queued by this plan x its turns\n"
              "                hot_gain = g1 * max([e_[3] or 1 for s_ in plan if s_[0] == 'use' for e_ in s_[1].effects\n"
              "                                     if e_[0] == E_HEAL and (e_[3] or 0) > 1] + [1])\n"
              "                v += k_aggr * HOT_W * hot_gain / a_max\n")
    return src


def rep(src, a, b, n=1):
    assert src.count(a) == n, (src.count(a), a[:100])
    return src.replace(a, b)


def set_sw(src, k, v):
    pat = re.compile(r'^(%s) = [^\n#]*?(\s*#[^\n]*)?$' % re.escape(k), re.M)
    assert len(pat.findall(src)) == 1, 'switch %s: %d assignments' % (k, len(pat.findall(src)))
    return pat.sub(lambda m: '%s = %s%s' % (k, v, m.group(2) or ''), src)


def get_sw(src, k):
    m = re.search(r'^%s = ([^\n#]*?)\s*(#[^\n]*)?$' % re.escape(k), src, re.M)
    return m.group(1).strip()


def build(variant, types=MODE_TYPES):
    with tempfile.TemporaryDirectory() as tmp:
        src = chain(tmp, VARIANT_BASE.get(variant))
    if variant == 'payou':
        src = payou_loop(src)
    # 1b. ungated chain change: the plan dedup keys special items (jump / grapple / inversion) by target cell too
    src = rep(src, "        sig = tuple((s[0], s[1] if s[0] == 'move' else ((s[1].id, s[2]) if s[1].special else s[1].id)) for s in plan)\n",
              "        sig = tuple((s[0], s[1] if s[0] == 'move' else ((s[1].id, s[2]) if (s[1].special and (JUMP_REACH or GRAPPLE or INV_ON)) else s[1].id)) for s in plan)\n")
    # 2. the ladder -> tournament-base delta behind SUMMONS
    src = rep(src, "        self.fx_self = [x for x, g in zip(self.fx, tg) if x[4] or ((g & T_CASTER) and (g & T_LEEK))]\n",
              "        self.fx_self = [x for x, g in zip(self.fx, tg) if x[4] or ((g & T_CASTER) and (not SUMMONS or (g & T_LEEK)))]\n")
    src = rep(src, "        if not it.fx_self:\n            continue                    # lands on summons only\n",
              "        if SUMMONS and not it.fx_self:\n            continue                    # lands on summons only\n")
    src = rep(src, "        A = snapshot(m, [x for x in mine if not x.summoned])\n",
              "        A = snapshot(m, [x for x in mine if not x.summoned] if SUMMONS else mine)\n")
    src = rep(src, "        if sm_first:\n            tr += summon_try(tgt)\n",
              "        if SUMMONS and sm_first:\n            tr += summon_try(tgt)\n")
    src = rep(src, "        if not sm_first:\n            tr += summon_try(tgt)\n",
              "        if SUMMONS and not sm_first:\n            tr += summon_try(tgt)\n")
    src = rep(src, "SUMMON_CHIPS = (", "SUMMONS = False        # summons + summon-only effects (tournament base delta)\nSUMMON_CHIPS = (")
    # 3. modes: the tournament values, then the ladder ones as the file's defaults
    tour = {k: get_sw(src, k) for k in BASE if k != 'SUMMONS'}
    tour['SUMMONS'] = 'True'
    for k, v in BASE.items():
        src = set_sw(src, k, v)
    for k, v in VARIANTS[variant].items():
        src = set_sw(src, k, v)
    table = ', '.join("'%s': %s" % (k, tour[k]) for k in sorted(tour))
    src = rep(src, "def turn():\n    global LAST_LIVES\n", '''# ---- modes (tools/v10_modes.py): battle royale, war and chest hunts play the AI tournament code of 2026-11
MODE_SW = {%s}
MODE_TYPES = %r
MODE_TYPE_SW = %s
MODE_SET = [False]


def apply_mode():
    if MODE_SET[0]:
        return
    MODE_SET[0] = True
    try:
        t = Fight.type
    except Exception:
        return
    if t in MODE_TYPES:
        g = globals()
        for k, v in MODE_SW.items():
            g[k] = v
        for k, v in MODE_TYPE_SW.get(t, {}).items():
            g[k] = v
        log('V10M mode %%s: tournament switches on' %% t)


def turn():
    global LAST_LIVES
    apply_mode()
''' % (table, tuple(types), '{' + ', '.join('%d: {%s}' % (t, ', '.join("'%s': %s" % kv for kv in sorted(d.items()))) for t, d in MODE_TYPE_SW.items()) + '}'))
    compile(src, 'v10_modes', 'exec')
    return src


if __name__ == '__main__':
    variant, out = sys.argv[1], sys.argv[2]
    ty = next((a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--types=')), None)
    # --set=K=V,K=V: ladder switches on top of the variant's (2026-11-27: SELF_ORDER=True, WIS buff before the heals)
    for kv in ','.join(a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--set=')).split(','):
        if kv:
            k, v = kv.split('=', 1); VARIANTS[variant][k] = v
    s = build(variant, tuple(int(x) for x in ty.split(',')) if ty else MODE_TYPES)
    open(out, 'w').write(s)
    print('wrote %s (%d bytes), variant %s' % (out, len(s), variant))
