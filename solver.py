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
