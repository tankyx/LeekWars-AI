"""Stand-ins for the V11 names the race code reads (offline use)."""
E_DAMAGE, E_HEAL, E_REL_SHIELD, E_ABS_SHIELD, E_POISON, E_NOVA = 1, 2, 5, 6, 13, 30
E_BUFF_STR, E_RAW_STR, E_RAW_MAG, E_RAW_SCI, E_RAW_POW, E_BUFF_WIS, E_RAW_WIS = 3, 38, 39, 40, 52, 22, 44
FFA_N = [1]


class _F:
    turn = 0


Fight = _F()


def avg(e):
    return (e[1] + e[2]) / 2.0
