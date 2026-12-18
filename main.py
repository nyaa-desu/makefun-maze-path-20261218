import os

# Byte-translation tables.
# _TAB:  '.'/'E' -> 0 (open), everything else -> 1 (wall/visited)
# _TAB_B: '.' -> 0, 'S' -> 2, 'E' -> 3, everything else -> 1
# _TAB_BIT: '.'/'S'/'E' -> '1', '#' -> '0' (for int(..., 2) bitsets)
_TAB = bytes(0 if i in (46, 69) else 1 for i in range(256))
_TAB_B = bytes(0 if i == 46 else 2 if i == 83 else 3 if i == 69 else 1
               for i in range(256))
_TAB_BIT = bytes(48 if i == 35 else 49 if i in (46, 83, 69) else i
                 for i in range(256))


def _single(chunk, stride):
    """Level BFS from S on a padded byte grid (marks claimed cells 1)."""
    wall = b"\x01" * stride
    g = bytearray(wall + chunk.translate(_TAB) + b"\x01" + wall)
    target = chunk.find(69) + stride
    frontier = [chunk.find(83) + stride]
    g[frontier[0]] = 1
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        ap = nxt.append
        for p in frontier:
            n = p - 1
            if not g[n]:
                if n == target:
                    return depth
                g[n] = 1
                ap(n)
            n = p + 1
            if not g[n]:
                if n == target:
                    return depth
                g[n] = 1
                ap(n)
            n = p - stride
            if not g[n]:
                if n == target:
                    return depth
                g[n] = 1
                ap(n)
            n = p + stride
            if not g[n]:
                if n == target:
                    return depth
                g[n] = 1
                ap(n)
        frontier = nxt
    return -1


def _bidir(chunk, stride):
    """Alternating level BFS from both ends.

    After 100 rounds, if the visited balls are still tiny the maze is
    corridor/tree-like: bidirectional overhead buys nothing there, so
    restart as a plain single-direction BFS. Branching mazes (looped,
    many dead-end subtrees off a short path) keep the bidirectional
    search, which also dies fast when either end is enclosed.
    """
    wall = b"\x01" * stride
    g = bytearray(wall + chunk.translate(_TAB_B) + b"\x01" + wall)
    fa = [chunk.find(83) + stride]
    fb = [chunk.find(69) + stride]
    da = db = 0
    visited = 2
    rounds = 0
    while fa and fb:
        nxt = []
        ap = nxt.append
        for p in fa:
            n = p - 1
            b = g[n]
            if not b:
                g[n] = 2
                ap(n)
            elif b == 3:
                return da + db + 1
            n = p + 1
            b = g[n]
            if not b:
                g[n] = 2
                ap(n)
            elif b == 3:
                return da + db + 1
            n = p - stride
            b = g[n]
            if not b:
                g[n] = 2
                ap(n)
            elif b == 3:
                return da + db + 1
            n = p + stride
            b = g[n]
            if not b:
                g[n] = 2
                ap(n)
            elif b == 3:
                return da + db + 1
        fa = nxt
        da += 1
        if not fa:
            return -1
        nxt = []
        ap = nxt.append
        for p in fb:
            n = p - 1
            b = g[n]
            if not b:
                g[n] = 3
                ap(n)
            elif b == 2:
                return da + db + 1
            n = p + 1
            b = g[n]
            if not b:
                g[n] = 3
                ap(n)
            elif b == 2:
                return da + db + 1
            n = p - stride
            b = g[n]
            if not b:
                g[n] = 3
                ap(n)
            elif b == 2:
                return da + db + 1
            n = p + stride
            b = g[n]
            if not b:
                g[n] = 3
                ap(n)
            elif b == 2:
                return da + db + 1
        fb = nxt
        db += 1
        if not fb:
            return -1
        rounds += 1
        if rounds <= 100:
            visited += len(fa) + len(fb)
            if rounds == 100 and visited < 1200:
                return _single(chunk, stride)
    return -1


def _bitset(chunk, cols, probe_rounds):
    """Bitset level BFS (one Python int per grid) for open/low-wall mazes.

    The grid is padded with a wall border so shifts by 1 and by the row
    width can never wrap into a real cell. A short probe from E first
    catches an enclosed target (which a single-direction search would
    only discover after flooding the whole S component); then the main
    search runs single-direction from S, reusing the open mask.
    """
    width = cols + 2
    body = b"0" + chunk.translate(_TAB_BIT).replace(b"\n", b"00") + b"0"
    full = b"0" * width + body + b"0" * width
    total = len(full)
    open_mask = int(full, 2)
    si = chunk.find(83)
    ei = chunk.find(69)
    sp = (si // (cols + 1) + 1) * width + (si % (cols + 1)) + 1
    ep = (ei // (cols + 1) + 1) * width + (ei % (cols + 1)) + 1
    start = 1 << (total - 1 - sp)
    target = 1 << (total - 1 - ep)
    frontier = target
    unvisited = open_mask ^ frontier
    for depth in range(1, probe_rounds + 1):
        nxt = ((frontier >> 1) | (frontier << 1)
               | (frontier >> width) | (frontier << width)) & unvisited
        if nxt & start:
            return depth
        if not nxt:
            return -1
        unvisited ^= nxt
        frontier = nxt
    frontier = start
    unvisited = open_mask ^ frontier
    depth = 0
    while frontier:
        nxt = ((frontier >> 1) | (frontier << 1)
               | (frontier >> width) | (frontier << width)) & unvisited
        depth += 1
        if nxt & target:
            return depth
        unvisited ^= nxt
        frontier = nxt
    return -1


def solve(chunk):
    nl = chunk.find(b"\n")
    cols = nl if nl >= 0 else len(chunk)
    cells = len(chunk) - chunk.count(10)
    if cells >= 4000:
        walls = chunk.count(35)
        if walls * 100 < cells * 31:
            # Open / random-wall / pillar mazes: frontier is huge and
            # shallow, so C-speed bitset expansion wins.
            return _bitset(chunk, cols, 8 if walls * 100 < cells * 15 else 24)
    return _bidir(chunk, cols + 1)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    out = "\n".join(str(solve(c)) for c in data.split(b"\n\n")) + "\n"
    with open("/output/" + name[:-3] + ".out", "w") as f:
        f.write(out)


if __name__ == "__main__":
    main()
