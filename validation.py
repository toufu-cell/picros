def validate_clues(clues: list[int]) -> str | None:
    if not clues:
        return "ヒントが空です"
    if any(c < 0 for c in clues):
        return "負数は使用できません"
    if len(clues) > 1 and 0 in clues:
        return "0は他の数字と組み合わせできません"
    return None


def validate_puzzle(row_clues: list[list[int]], col_clues: list[list[int]]) -> str | None:
    """パズル全体のバリデーション。エラーがあればメッセージを返す。"""
    rows = len(row_clues)
    cols = len(col_clues)

    if rows > 50 or cols > 50 or rows < 1 or cols < 1:
        return "サイズは1〜50の範囲で指定してください"

    for i, clues in enumerate(row_clues):
        err = validate_clues(clues)
        if err:
            return f"行{i + 1}: {err}"
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > cols:
            return f"行{i + 1}のヒントが列数を超えています"

    for i, clues in enumerate(col_clues):
        err = validate_clues(clues)
        if err:
            return f"列{i + 1}: {err}"
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > rows:
            return f"列{i + 1}のヒントが行数を超えています"

    return None
