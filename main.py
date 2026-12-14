"""64-Maze Blitz solver: shortest 4-directional path in up to 64 mazes.

Strategy (hybrid, chosen per maze while searching):

1. Bit-parallel BFS.  The whole maze is one big integer: one bit per cell
   in a padded grid (stride = C + 2, a wall column on each side and a wall
   row top/bottom, so left/right shifts can never wrap into the next row).
   One BFS level is a handful of C-implemented big-int shifts/ORs/ANDs that
   expand the entire frontier at once, which is extremely fast when the
   frontier is wide (open grids, typical random mazes).

2. Cell BFS fallback.  Bit-parallel cost grows with distance x grid width,
   so a long snake corridor (frontier of 1 cell, distance in the thousands)
   is its worst case.  At distance 64, R + C and 2(R + C) the frontier
   width is checked; a narrow frontier (<= 8 cells), or reaching the hard
   limit 4(R + C) levels, switches to a plain queue BFS whose cost is
   proportional to the number of cells visited.  The switch restarts the
   search, but the wasted bit-parallel levels are bounded and small.

Parsing is bytes-based throughout: split() tokenises the input, and each
row is turned into mask bits with bytes.translate() + int(..., 2), both
C-speed, instead of a per-cell Python loop.

Input : the single /input/<id>.in file.  T, then per maze "R C" and R rows
        of C characters from {'.', '#', 'S', 'E'}.
Output: /output/<id>.out with T lines, the minimum number of steps from S
        to E, or -1 when E is unreachable.
"""

import os

# Row -> binary-string translation: '#' is a wall bit, everything else free.
# The padding '1' characters added around each row are not in the table and
# pass through unchanged.
_WALL_TABLE = bytes.maketrans(b"#SE.", b"1000")
# Row -> blocked-byte translation for the cell BFS (1 = wall, 0 = free).
_CELL_TABLE = bytes.maketrans(b"#SE.", b"\x01\x00\x00\x00")

# int.bit_count() exists on Python 3.10+; keep a fallback for older judges.
if hasattr(int, "bit_count"):
    _popcount = int.bit_count
else:  # pragma: no cover
    def _popcount(x):
        return bin(x).count("1")


def _cell_bfs(rows, r_count, c_count, s_index, e_index):
    """Plain queue BFS on a padded bytearray; cost ~ cells visited."""
    stride = c_count + 2
    border = b"\x01" * stride
    blocked = bytearray(
        border
        + b"".join(b"\x01" + row.translate(_CELL_TABLE) + b"\x01" for row in rows)
        + border
    )
    s_row, s_col = divmod(s_index, c_count)
    e_row, e_col = divmod(e_index, c_count)
    start = (s_row + 1) * stride + 1 + s_col
    goal = (e_row + 1) * stride + 1 + e_col

    queue = [start]
    blocked[start] = 1
    append = queue.append
    head = 0
    dist = 0
    while head < len(queue):
        end = len(queue)
        level = queue[head:end]
        head = end
        if goal in level:  # C-speed scan of this BFS level
            return dist
        for pos in level:
            nb = pos - 1
            if not blocked[nb]:
                blocked[nb] = 1
                append(nb)
            nb = pos + 1
            if not blocked[nb]:
                blocked[nb] = 1
                append(nb)
            nb = pos - stride
            if not blocked[nb]:
                blocked[nb] = 1
                append(nb)
            nb = pos + stride
            if not blocked[nb]:
                blocked[nb] = 1
                append(nb)
        dist += 1
    return -1


def solve_maze(rows, r_count, c_count):
    """Minimum steps from S to E in one maze, or -1 if unreachable."""
    # Defensive normalisation; well-formed input never triggers this.
    if min(map(len, rows)) != c_count or max(map(len, rows)) != c_count:
        rows = [row[:c_count].ljust(c_count, b"#") for row in rows]

    joined = b"".join(rows)
    s_index = joined.find(b"S")
    e_index = joined.find(b"E")
    if s_index < 0 or e_index < 0:
        return -1
    if s_index == e_index:
        return 0

    stride = c_count + 2
    # Wall mask.  Row i occupies bits [(R-i)*stride, (R-i+1)*stride); the
    # first character of a row is the most significant bit of its slice,
    # so column c sits at offset stride-2-c inside the slice.  The padded
    # '1' on both sides of every row plus the all-wall border rows make
    # horizontal shifts wrap-proof: a step off the left/right edge lands
    # on a wall bit and is masked out.
    border = (1 << stride) - 1
    walls = border | (border << ((r_count + 1) * stride))
    shift = r_count * stride
    for row in rows:
        walls |= int((b"1" + row + b"1").translate(_WALL_TABLE), 2) << shift
        shift -= stride

    s_row, s_col = divmod(s_index, c_count)
    e_row, e_col = divmod(e_index, c_count)
    start = (r_count - s_row) * stride + (stride - 2 - s_col)
    goal_bit = 1 << ((r_count - e_row) * stride + (stride - 2 - e_col))

    # Free cells not yet visited.  Maintaining this set directly saves a
    # separate visited mask: each level's frontier is carved out of it.
    unvisited = ((1 << ((r_count + 2) * stride)) - 1) ^ walls
    frontier = 1 << start
    unvisited ^= frontier

    manhattan = abs(s_row - e_row) + abs(s_col - e_col)
    soft = r_count + c_count          # first frontier-width checkpoint
    hard = max(256, 4 * soft)         # unconditional switch to cell BFS
    dist = 0
    while frontier:
        if dist >= manhattan and frontier & goal_bit:
            return dist
        if dist >= hard or (
            (dist == 64 or dist == soft or dist == 2 * soft)
            and _popcount(frontier) <= 8
        ):
            # Long, narrow search: cell BFS is cheaper from here.
            return _cell_bfs(rows, r_count, c_count, s_index, e_index)
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << stride)
            | (frontier >> stride)
        ) & unvisited
        unvisited ^= frontier
        dist += 1
    return -1


def solve_bytes(data):
    """Solve a whole input file's bytes, returning the output bytes."""
    tokens = data.split()
    if not tokens:
        return b""
    total = int(tokens[0])
    index = 1
    answers = []
    for _ in range(total):
        r_count = int(tokens[index])
        c_count = int(tokens[index + 1])
        index += 2
        rows = tokens[index:index + r_count]
        index += r_count
        answers.append(str(solve_maze(rows, r_count, c_count)))
    if not answers:
        return b""
    return ("\n".join(answers) + "\n").encode()


def main():
    in_dir = os.environ.get("INPUT_DIR", "/input")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    if not names:
        names = os.listdir(in_dir)
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as handle:
        result = solve_bytes(handle.read())
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as handle:
        handle.write(result)


if __name__ == "__main__":
    main()
