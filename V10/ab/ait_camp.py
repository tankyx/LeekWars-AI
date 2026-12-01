# test bot (round 6 draws): helmet + protein on cooldown, walks 2 turns toward the centre, then parks; never attacks
def turn():
    m = Fight.me
    for c in (m.chips or []):
        try:
            if c.name in ('helmet', 'protein') and m.canUseChip(c, m):
                m.useChip(c, m)
        except Exception:
            pass
    if Fight.turn <= 2:
        try:
            m.moveToward(Cell.get(306))
        except Exception:
            pass
