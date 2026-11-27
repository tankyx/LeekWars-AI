#!/usr/bin/env python3
"""v11_build.py: V11, ONE LeekWars Python AI file for every leek and every fight (replaces v10.py, v10_gtgabi.py,
v10_payou.py and the AI-tournament files).

    python3 tools/v11_build.py --merge      # re-derive the superset from today's patch chain -> V11/merge/v11_merge.py
    python3 tools/v11_build.py --split      # --merge, then split it into V11/src/NN_*.py (overwrites V11/src!)
    python3 tools/v11_build.py --from-src   # concatenate V11/src -> V11/v11.py + minified V11/v11.min.py (the normal build)
    python3 tools/v11_build.py --check      # --merge and --from-src, and the two outputs must be byte-identical

Merge recipe (all steps are the existing patch scripts, unmodified, run on temp copies; nothing under data/ is written):
  1. tools/v10_modes.py chain on Payou's branch (V10/ab/dep9_payou.py): build_r2f.sh -> build_r3.sh -> mk_hunt ->
     mk_support -> mk_turret TUR_FORCE=40 -> mk_ff -> mk_chest, applied to dep9_payou as one patch (v10_modes.chain)
  2. tournament steps on top: mk_blaser -> mk_r4y -> mk_mage -> mk_r5 HEAL_WPN_WIS=0 (0 = no WIS gate, as r5c)
  3. Payou's plan-loop terms (v10_modes.payou_loop, adapted to mk_r5's POIS_K) and v10_modes.build()'s ladder edits
     (dedup key, SUMMONS delta, every chain switch back to its ladder value)
  4. tools/mk_reply.py REPLY_KILL=False REPLY_INV=False
  5. V11 gates (FF_HEAL, COVID_SPREAD on the V10C log, HEAL_WPN_WIS 0 = off, SUMMON_CHIPS / load-time dispatch rebuilt
     after the profile) and the profile / context layer (from V11/merge/profile_template.py; after the split,
     V11/src/88_profile.py is the source to edit).
Every switch at the ladder (main) value as the file default: with no profile applied the file plays V10/ab/lad_main_so.py.
"""
import glob, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import v10_modes as V          # noqa: E402  (chain helpers: rep / set_sw / get_sw / BASE / BASE_FIXES)

AIT = os.path.join(ROOT, 'tools', 'ait')
V11 = os.path.join(ROOT, 'V11')
SRC = os.path.join(V11, 'src')
PAYOU_BASE = 'V10/ab/dep9_payou.py'
LADDER_STEPS = [('mk_hunt', []), ('mk_support', []), ('mk_turret', ['TUR_FORCE=40']), ('mk_ff', []), ('mk_chest', [])]
TOURN_STEPS = [('mk_blaser', []), ('mk_r4y', []), ('mk_mage', []), ('mk_r5', ['HEAL_WPN_WIS=0'])]
REPLY_STEP = ('mk_reply', ['REPLY_KILL=False', 'REPLY_INV=False'])
PROFILE_TEMPLATE = os.path.join(V11, 'merge', 'profile_template.py')   # 88_profile source for --merge (@MODE_SW@ = chain values)

# ladder value of the switches the tournament steps added (r5c values live in the profile table, 88_profile)
T_LADDER = dict(BLASER='False', DRIP_SUP='False', TUR_NEAR='False', GRAP_MIN_D='1', DRIP_FIRST='False', DRIP_NEAR='8',
                SUM_PRE='False', SUM_PRE_D='14', BULB_COLLAR='True', SUMMON_W='False', BULB_FOCUS='False',
                BULB_FOCUS_MIN='0.8', POIS_K='1.0', HEAL_WPN='False', HEAL_WPN_WIS='0')
# Payou's switches (dep9_payou values) back to the main values (main has the code hardcoded / absent)
P_LADDER = dict(COVID_SPREAD='False', SELF_ANTIDOTE='False', ANTI_LAST='False', SHK_CLEANSE='False',
                HOT_PREFIX='False', SWORD_AIR='False', FIX_RECAST='False', SHK_TP_W='1.0', HOT_W='0.0')


def sh(cmd, **kw):
    subprocess.run(cmd, check=True, cwd=ROOT, stdout=subprocess.DEVNULL, **kw)


def step(tmp, src, name, args, k):
    a, b = '%s/s%02d_in.py' % (tmp, k), '%s/s%02d_%s.py' % (tmp, k, name)
    open(a, 'w').write(src)
    script = os.path.join(HERE, name + '.py') if name == 'mk_reply' else os.path.join(AIT, name + '.py')
    sh([sys.executable, script, a, b] + args)
    return open(b).read()


def chain_payou(tmp):
    """= v10_modes.chain(tmp, PAYOU_BASE), without its data/ait/port/last_base.{py,rej} side files."""
    sh(['bash', os.path.join(AIT, 'build_r2f.sh'), tmp + '/r2f.py'])
    sh(['bash', os.path.join(AIT, 'build_r3.sh'), tmp + '/r3x.py'], env=dict(os.environ, BASE=tmp + '/r2f.py'))
    cur = tmp + '/r3x.py'
    for k, (s, args) in enumerate(LADDER_STEPS):
        out = '%s/c%d.py' % (tmp, k)
        sh([sys.executable, os.path.join(AIT, s + '.py'), cur, out] + args)
        cur = out
    r2a = os.path.join(ROOT, 'V10/ab/ait_r2a.py')
    d1 = subprocess.run(['diff', '-u', os.path.join(ROOT, 'V10/ab/dep7_main.py'), r2a], capture_output=True, text=True).stdout
    d2 = subprocess.run(['diff', '-u', r2a, cur], capture_output=True, text=True).stdout
    open(tmp + '/d1.patch', 'w').write(d1); open(tmp + '/d2.patch', 'w').write(d2)
    b = tmp + '/base.py'
    open(b, 'w').write(open(os.path.join(ROOT, PAYOU_BASE)).read())
    subprocess.run(['patch', '-s', b, tmp + '/d1.patch'], check=True, stdout=subprocess.DEVNULL)
    src = open(b).read(); r = open(r2a).read()
    a0 = "    for _, _, gi, plan, r in order:\n"; a1 = "    return best, evaluated\n"
    src = src[:src.index(a0)] + r[r.index(a0):r.index(a1)] + src[src.index(a1):]
    open(b, 'w').write(src)
    subprocess.run(['patch', '-s', '-F0', b, tmp + '/d2.patch', '-r', tmp + '/d2.rej'], cwd=tmp, stdout=subprocess.DEVNULL)
    src = open(b).read()
    import rej_apply
    if os.path.exists(tmp + '/d2.rej'):
        src, fails = rej_apply.apply_rej(src, open(tmp + '/d2.rej').read())
        left = [g for g in fails if not any(k in ''.join(g[1]) for k in V.BASE_FIX_COVERS)]
        assert not left, 'unresolved chain changes: %s' % [''.join(g[1] + ['=>'] + g[2])[:160] for g in left]
    for a, c in V.BASE_FIXES:
        if c not in src:
            src = V.rep(src, a, c)
    return src


def payou_loop(src):
    """v10_modes.payou_loop with mk_r5's POIS_K on the lasting line (0.5 * 1.0 * x == 0.5 * x exactly)."""
    old = "        lasting = 0.5 * POIS_K * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n"
    tmp_ = "        lasting = 0.5 * (B1['pf'] - B['pf']) + max(0.0, B1['burn'] - B['burn'])\n"
    src = V.rep(src, old, tmp_)
    src = V.payou_loop(src)
    return V.rep(src, "        lasting = 0.5 * d_pf + max(0.0, B1['burn'] - B['burn'])\n",
                 "        lasting = 0.5 * POIS_K * d_pf + max(0.0, B1['burn'] - B['burn'])\n")


def ladder_edits(src):
    """v10_modes.build() steps 1b-3 (without the MODE_SW table, which is in the profile layer)."""
    rep = V.rep
    src = rep(src, "        sig = tuple((s[0], s[1] if s[0] == 'move' else ((s[1].id, s[2]) if s[1].special else s[1].id)) for s in plan)\n",
              "        sig = tuple((s[0], s[1] if s[0] == 'move' else ((s[1].id, s[2]) if (s[1].special and (JUMP_REACH or GRAPPLE or INV_ON)) else s[1].id)) for s in plan)\n")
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
    src = rep(src, "SUM_PRE = ", "SUMMONS = False        # summons + summon-only effects (tournament base delta)\nSUM_PRE = ")
    tour = {k: V.get_sw(src, k) for k in V.BASE if k != 'SUMMONS'}
    tour['SUMMONS'] = 'True'
    for k, v in V.BASE.items():
        src = V.set_sw(src, k, v)
    src = V.set_sw(src, 'SELF_ORDER', 'True')            # lad_*_so: --set=SELF_ORDER=True (2026-11-27)
    for k, v in list(T_LADDER.items()) + list(P_LADDER.items()):
        src = V.set_sw(src, k, v)
    return src, tour


def v11_gates(src, tour):
    rep = V.rep
    # C1: mk_blaser's heal netting in the friendly-fire cost (ungated in the chain) behind FF_HEAL
    src = rep(src, "        tot += w * max(0.0, shot_dmg(it, A, f) - shot_heal(it, A, f))\n",
              "        tot += w * (max(0.0, shot_dmg(it, A, f) - shot_heal(it, A, f)) if FF_HEAL else shot_dmg(it, A, f))\n")
    src = rep(src, "def shot_heal(it, A, f):\n",
              "FF_HEAL = False        # friendly-fire cost of a healing weapon = its damage minus its heal on the ally (mk_blaser)\n\n\n"
              "def shot_heal(it, A, f):\n")
    # HEAL_WPN_WIS: 0 = no WIS gate at all (r5c), not `>= 0`
    src = rep(src, "    if HEAL_WPN and base_wis(m) >= HEAL_WPN_WIS:\n",
              "    if HEAL_WPN and (not HEAL_WPN_WIS or base_wis(m) >= HEAL_WPN_WIS):\n")
    src = rep(src, "HEAL_WPN_WIS = 0      # ... only", "HEAL_WPN_WIS = 0      # 0 = no gate; ... only")
    # SUMMON_CHIPS follows SUM_PRE at runtime (rebuilt by bind_dispatch)
    src = rep(src, "SUMMON_CHIPS = ('fire_bulb', 'iced_bulb', 'rocky_bulb') + (SUM_PRE_CHIPS if SUM_PRE else ())",
              "SUMMON_BASE = ('fire_bulb', 'iced_bulb', 'rocky_bulb')\n"
              "SUMMON_CHIPS = SUMMON_BASE + (SUM_PRE_CHIPS if SUM_PRE else ())")
    # the V10C covid log (Payou's branch, ungated) behind COVID_SPREAD
    src = rep(src, "        if cxl is not None and (A.get('cov') or B.get('cov') or cxl.b_antidote or cxl.b_cleanse):\n",
              "        if COVID_SPREAD and cxl is not None and (A.get('cov') or B.get('cov') or cxl.b_antidote or cxl.b_cleanse):\n")
    # Payou-only computations nobody reads without COVID_SPREAD (ops only)
    src = rep(src, "        self.propag = max([int(e[1] or 0) for e in self.effects if e[0] == 43] + [0])    # covid: spread radius\n",
              "        self.propag = max([int(e[1] or 0) for e in self.effects if e[0] == 43] + [0]) if COVID_SPREAD else 0    # covid: spread radius\n")
    src = rep(src, "        self.a_anti = next((it.id for it in A0['items'] if not it.weapon and E_ANTIDOTE in it.types and it.current_cooldown() <= 1), None)\n",
              "        self.a_anti = next((it.id for it in A0['items'] if not it.weapon and E_ANTIDOTE in it.types and it.current_cooldown() <= 1), None) if COVID_SPREAD else None\n")
    # load-time dispatch: keep the plain bindings under a second name (bind_dispatch re-binds after the profile)
    src = rep(src, "if CPU_STOP and _tm is not None:\n    over = over_cpu\n",
              "over_ops = over        # bind_dispatch (88_profile) re-binds `over` after the profile\n"
              "if CPU_STOP and _tm is not None:\n    over = over_cpu\n")
    src = rep(src, "if REPLY_VACATE:\n    Ctx.enemy_cells = Ctx.enemy_cells_v",
              "Ctx.enemy_cells_p = Ctx.enemy_cells       # bind_dispatch (88_profile) re-binds after the profile\n"
              "if REPLY_VACATE:\n    Ctx.enemy_cells = Ctx.enemy_cells_v")
    # the profile layer: before 90_main, applied at the top of turn()
    prof = open(PROFILE_TEMPLATE).read()
    table = ', '.join("'%s': %s" % (k, tour[k]) for k in sorted(tour))
    prof = prof.replace('@MODE_SW@', table)
    src = rep(src, "# ---- 90_main: turn loop ----", prof + "# ---- 90_main: turn loop ----")
    src = rep(src, "def turn():\n    global LAST_LIVES\n", "def turn():\n    global LAST_LIVES\n    apply_profile()\n")
    src = rep(src, "# V10 — GENERATED by tools/v10_build.py from V10/src (do not edit this file)\n",
              "# V11 — GENERATED by tools/v11_build.py from V11/src (do not edit this file; see V11/README.md)\n")
    return src


def merge():
    """Today's patch chain -> the V11 superset (see the module docstring)."""
    with tempfile.TemporaryDirectory() as tmp:
        src = chain_payou(tmp)
        k = 0
        for k, (n, a) in enumerate(TOURN_STEPS):
            src = step(tmp, src, n, a, k)
        src = payou_loop(src)
        src, tour = ladder_edits(src)
        src = step(tmp, src, REPLY_STEP[0], REPLY_STEP[1], k + 1)
    src = v11_gates(src, tour)
    compile(src, 'v11_merge', 'exec')
    return src


# ------------------------------------------------------------------ source tree
# module boundaries: the "# ---- NN_name" markers of V10/src plus three split points inside 80 / 90 (no reordering:
# the concatenation of V11/src must give the merged file byte for byte)
SPLITS = [('00_compat', '# ---- 00_compat:'), ('05_value_data', '# ---- 05_value_data:'), ('10_items', '# ---- 10_items:'),
          ('20_state', '# ---- 20_state:'), ('30_rules', '# ---- 30_rules:'), ('40_value', '# ---- 40_value:'),
          ('50_sim', '# ---- 50_sim:'), ('60_search', '# ---- 60_search:'), ('80_boss', '# ---- 80_boss:'),
          ('82_pumpkin', '# ---- Evil Pumpkin (boss 3)'), ('84_squad', '# ---- squad play (v20)'),
          ('88_profile', '# ---- 88_profile:'), ('90_main', '# ---- 90_main:'),
          ('95_tournament', '# ---- AI tournament: summons')]
HEADER = '# V11 — GENERATED by tools/v11_build.py from V11/src (do not edit this file; see V11/README.md)\n'


def split(src):
    """merged file -> {module name: text}; 05_value_data is not kept (generated from the value model, as v10_build)."""
    assert src.startswith(HEADER)
    pos = []
    for name, mark in SPLITS:
        i = src.index('\n' + mark) + 1
        assert src.count('\n' + mark) == 1, mark
        pos.append((i, name))
    assert [p for p, _ in pos] == sorted(p for p, _ in pos), 'module order'
    mods = {}
    cuts = [len(HEADER)] + [p for p, _ in pos][1:] + [len(src)]
    names = [n for _, n in pos]
    assert src[len(HEADER):pos[0][0]].strip() == '', 'text between the header and 00_compat'
    cuts[0] = pos[0][0]
    for k, name in enumerate(names):
        mods[name] = src[cuts[k]:cuts[k + 1]]
    vd = value_block()
    assert mods['05_value_data'] == vd, '05_value_data differs from tools/v10_build.value_data() on data/prod/value_mono.json'
    del mods['05_value_data']
    return src[:pos[0][0]], mods


def value_block():
    import v10_build
    return v10_build.value_data() + '\n\n'


def from_src():
    files = sorted(glob.glob(os.path.join(SRC, '[0-9][0-9]_*.py')))
    assert files, 'no modules in ' + SRC
    head = open(os.path.join(SRC, 'HEADER.txt')).read()
    parts = [head]; done = False
    for f in files:
        if not done and os.path.basename(f) > '05':
            parts.append(value_block()); done = True
        parts.append(open(f).read())
    src = ''.join(parts)
    compile(src, 'v11', 'exec')
    return src


def write_split(src):
    head, mods = split(src)
    os.makedirs(SRC, exist_ok=True)
    for f in glob.glob(os.path.join(SRC, '[0-9][0-9]_*.py')):
        os.remove(f)
    open(os.path.join(SRC, 'HEADER.txt'), 'w').write(head)
    for name, text in mods.items():
        open(os.path.join(SRC, name + '.py'), 'w').write(text)
    print('split into %d modules in %s' % (len(mods), SRC))


def write_outputs(src):
    import upload_v10
    os.makedirs(V11, exist_ok=True)
    open(os.path.join(V11, 'v11.py'), 'w').write(src)
    mini = upload_v10.minify(src)
    open(os.path.join(V11, 'v11.min.py'), 'w').write(mini)
    print('wrote V11/v11.py (%d bytes) and V11/v11.min.py (%d bytes)' % (len(src.encode()), len(mini.encode())))


def main():
    args = sys.argv[1:]
    if '--merge' in args or '--split' in args or '--check' in args:
        src = merge()
        os.makedirs(os.path.join(V11, 'merge'), exist_ok=True)
        open(os.path.join(V11, 'merge', 'v11_merge.py'), 'w').write(src)
        print('merged: V11/merge/v11_merge.py (%d bytes)' % len(src.encode()))
        if '--split' in args:
            write_split(src)
        if '--check' in args:
            built = from_src()
            if built != src:
                import difflib
                d = list(difflib.unified_diff(src.splitlines(True), built.splitlines(True), 'merge', 'src', n=1))
                sys.stdout.writelines(d[:80])
                sys.exit('CHECK FAILED: V11/src does not rebuild the merged file (%d diff lines)' % len(d))
            print('CHECK OK: V11/src concatenation == merged file, byte for byte')
    if '--from-src' in args or not args:
        write_outputs(from_src())


if __name__ == '__main__':
    main()
