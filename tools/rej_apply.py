"""rej_apply.py: apply the hunks a `patch` run rejected, one change at a time.

Each rejected hunk is split into its change groups (runs of -/+ lines with the context lines around them). A group is
applied by exact text replacement with the most context that still matches exactly once in the file (context trimmed
from the outside, one line at a time, down to one line on one side). A group that matches nowhere / several places
is returned as a failure: no fuzzy placement."""


def hunks(rej):
    out = []; cur = None
    for line in rej.splitlines(True):
        if line.startswith('@@'):
            cur = []; out.append(cur)
        elif cur is not None and line[:1] in (' ', '-', '+'):
            cur.append(line)
        elif cur is not None and line.startswith('\\'):
            continue
    return out


def groups(h):
    """[(before context, removed, added, after context)] for each change run of a hunk."""
    res = []; i = 0; n = len(h)
    while i < n:
        if h[i][0] == ' ':
            i += 1; continue
        j = i
        while j < n and h[j][0] != ' ':
            j += 1
        b = i
        while b > 0 and h[b - 1][0] == ' ':
            b -= 1
        a = j
        while a < n and h[a][0] == ' ':
            a += 1
        res.append(([x[1:] for x in h[b:i]], [x[1:] for x in h[i:j] if x[0] == '-'], [x[1:] for x in h[i:j] if x[0] == '+'],
                    [x[1:] for x in h[j:a]]))
        i = j
    return res


def apply_group(src, g):
    before, rem, add, after = g
    for nb in range(len(before), -1, -1):
        for na in range(len(after), -1, -1):
            if nb + na == 0 and not rem:
                continue
            old = ''.join(before[len(before) - nb:] + rem + after[:na])
            if old and src.count(old) == 1:
                new = ''.join(before[len(before) - nb:] + add + after[:na])
                return src.replace(old, new), True
    return src, False


def apply_rej(src, rej):
    fails = []
    for h in hunks(rej):
        for g in groups(h):
            src, ok = apply_group(src, g)
            if not ok:
                fails.append(g)
    return src, fails
