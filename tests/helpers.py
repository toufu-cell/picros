def extract_clues(line: list[int]) -> list[int]:
    """0/1のラインからヒント数列を抽出する。"""
    clues = []
    count = 0
    for cell in line:
        if cell == 1:
            count += 1
        else:
            if count > 0:
                clues.append(count)
                count = 0
    if count > 0:
        clues.append(count)
    return clues if clues else [0]


def check_solution(
    grid: list[list[int]],
    row_clues: list[list[int]],
    col_clues: list[list[int]],
) -> bool:
    """解がヒントを全て満たしているか検証する。"""
    rows = len(grid)
    cols = len(grid[0])

    # 行チェック
    for r in range(rows):
        if extract_clues(grid[r]) != row_clues[r]:
            return False

    # 列チェック
    for c in range(cols):
        col = [grid[r][c] for r in range(rows)]
        if extract_clues(col) != col_clues[c]:
            return False

    return True
