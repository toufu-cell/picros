import time
from dataclasses import dataclass


@dataclass
class SolveResult:
    status: str  # "solved" | "unsat" | "timeout"
    grid: list[list[int]] | None


def solve_picross(
    row_clues: list[list[int]],
    col_clues: list[list[int]],
    timeout: float = 30.0,
    time_fn=None,
) -> SolveResult:
    """ピクロスを解く。time_fn はテスト用の時刻関数注入。"""
    if time_fn is None:
        time_fn = time.time
    rows = len(row_clues)
    cols = len(col_clues)
    start_time = time_fn()

    grid = [[-1] * cols for _ in range(rows)]

    def is_timeout() -> bool:
        return time_fn() - start_time > timeout

    def propagate(dirty_rows=None, dirty_cols=None) -> bool:
        """dirty queue ベースの制約伝播。矛盾があればFalse。"""
        if dirty_rows is None:
            dirty_rows = set(range(rows))
        if dirty_cols is None:
            dirty_cols = set(range(cols))

        while dirty_rows or dirty_cols:
            if is_timeout():
                return False

            while dirty_rows:
                r = dirty_rows.pop()
                result = solve_line(row_clues[r], grid[r])
                if result is None:
                    return False
                for c in range(cols):
                    if result[c] != grid[r][c]:
                        grid[r][c] = result[c]
                        dirty_cols.add(c)

            while dirty_cols:
                c = dirty_cols.pop()
                col = [grid[r][c] for r in range(rows)]
                result = solve_line(col_clues[c], col)
                if result is None:
                    return False
                for r in range(rows):
                    if result[r] != col[r]:
                        grid[r][c] = result[r]
                        dirty_rows.add(r)

        return True

    if is_timeout():
        return SolveResult(status="timeout", grid=None)

    if not propagate():
        if is_timeout():
            return SolveResult(status="timeout", grid=None)
        return SolveResult(status="unsat", grid=None)

    def find_unknown():
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == -1:
                    return (r, c)
        return None

    if find_unknown() is None:
        return SolveResult(status="solved", grid=grid)

    # バックトラッキング（変更セルの行・列のみ dirty に）
    def backtrack() -> bool:
        if is_timeout():
            return False
        pos = find_unknown()
        if pos is None:
            return True
        r, c = pos
        for value in [1, 0]:
            saved = [row[:] for row in grid]
            grid[r][c] = value
            if propagate(dirty_rows={r}, dirty_cols={c}) and backtrack():
                return True
            for i in range(rows):
                grid[i] = saved[i]
        return False

    if backtrack():
        return SolveResult(status="solved", grid=grid)

    if is_timeout():
        return SolveResult(status="timeout", grid=None)
    return SolveResult(status="unsat", grid=None)


def generate_possible_lines(clues: list[int], length: int) -> list[list[int]]:
    """ヒントとライン長から、可能な全パターンを生成する。"""
    if clues == [0]:
        return [[0] * length]

    min_length = sum(clues) + len(clues) - 1
    if min_length > length:
        return []

    results = []

    def backtrack(clue_idx: int, pos: int, line: list[int]):
        if clue_idx == len(clues):
            line.extend([0] * (length - pos))
            results.append(line)
            return
        clue = clues[clue_idx]
        remaining = sum(clues[clue_idx:]) + (len(clues) - clue_idx - 1)
        max_start = length - remaining
        for start in range(pos, max_start + 1):
            new_line = line + [0] * (start - pos) + [1] * clue
            if clue_idx < len(clues) - 1:
                new_line.append(0)
                backtrack(clue_idx + 1, start + clue + 1, new_line)
            else:
                backtrack(clue_idx + 1, start + clue, new_line)

    backtrack(0, 0, [])
    return results


def solve_line(clues: list[int], known: list[int]) -> list[int] | None:
    """DP/automatonベースのライン解析。
    known: -1=未確定, 0=白確定, 1=黒確定
    返り値: 更新後のknown。矛盾があればNone。
    """
    n = len(known)

    if clues == [0]:
        for k in known:
            if k == 1:
                return None
        return [0] * n

    # --- NFA状態の構築 ---
    states = []  # list of (clue_idx, offset)
    state_map = {}
    for ci in range(len(clues)):
        for off in range(clues[ci] + 1):
            state_map[(ci, off)] = len(states)
            states.append((ci, off))
    ACCEPT = len(states)
    state_map[(len(clues), 0)] = ACCEPT
    states.append((len(clues), 0))
    num_states = len(states)

    # --- 遷移テーブルの構築 ---
    transitions = [{0: set(), 1: set()} for _ in range(num_states)]

    for sid in range(num_states):
        ci, off = states[sid]
        if ci == len(clues):
            # accept状態: white self-loop
            transitions[sid][0].add(sid)
        elif off < clues[ci]:
            # ブロック内: must be black
            transitions[sid][1].add(state_map[(ci, off + 1)])
        else:
            # off == clues[ci]: ブロック完了後、must be white
            if ci + 1 < len(clues):
                transitions[sid][0].add(state_map[(ci + 1, 0)])
            else:
                transitions[sid][0].add(ACCEPT)
        # ブロック開始前のgap: off==0ならwhiteで自己ループ
        if off == 0 and ci < len(clues):
            transitions[sid][0].add(sid)

    # --- Forward pass ---
    dp_fwd = [set() for _ in range(n + 1)]
    dp_fwd[0].add(state_map[(0, 0)])
    cell_transitions = [set() for _ in range(n)]

    for pos in range(n):
        cell = known[pos]
        colors = [0, 1] if cell == -1 else [cell]
        for sid in dp_fwd[pos]:
            for color in colors:
                for dst in transitions[sid][color]:
                    dp_fwd[pos + 1].add(dst)
                    cell_transitions[pos].add((sid, color, dst))

    # --- 受理状態の判定 ---
    accepting = set()
    for sid in dp_fwd[n]:
        ci, off = states[sid]
        if (ci == len(clues) and off == 0) or \
           (ci == len(clues) - 1 and off == clues[ci]):
            accepting.add(sid)

    if not accepting:
        return None

    # --- Backward pass ---
    dp_bwd = [set() for _ in range(n + 1)]
    dp_bwd[n] = accepting

    for pos in range(n - 1, -1, -1):
        for (src_sid, color, dst_sid) in cell_transitions[pos]:
            if dst_sid in dp_bwd[pos + 1]:
                dp_bwd[pos].add(src_sid)

    # --- 各セルの値判定 ---
    result = list(known)
    for pos in range(n):
        if known[pos] != -1:
            continue
        can_be_black = False
        can_be_white = False
        for (src_sid, color, dst_sid) in cell_transitions[pos]:
            if src_sid in dp_fwd[pos] and dst_sid in dp_bwd[pos + 1]:
                if color == 1:
                    can_be_black = True
                else:
                    can_be_white = True
        if can_be_black and not can_be_white:
            result[pos] = 1
        elif can_be_white and not can_be_black:
            result[pos] = 0
        elif not can_be_black and not can_be_white:
            return None  # contradiction

    return result
