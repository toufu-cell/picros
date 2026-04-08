from tests.helpers import check_solution


def test_check_solution_valid():
    """正しい解はTrueを返す"""
    grid = [
        [0, 1, 0, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 1, 0, 0],
    ]
    row_clues = [[1, 1], [5], [3], [1]]
    col_clues = [[1], [3], [3], [3], [1]]
    assert check_solution(grid, row_clues, col_clues) is True


def test_check_solution_invalid_row():
    """行ヒントと合わない解はFalseを返す"""
    grid = [
        [1, 1, 0, 0, 0],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 1, 0, 0],
    ]
    row_clues = [[1, 1], [5], [3], [1]]  # 行0は[2]であるべきだが[1,1]を期待
    col_clues = [[1, 1], [2, 1], [1, 1, 1], [1, 1], [1]]
    assert check_solution(grid, row_clues, col_clues) is False


def test_check_solution_invalid_col():
    """列ヒントと合わない解はFalseを返す"""
    grid = [
        [0, 1, 0, 1, 0],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 1, 0, 0],
    ]
    row_clues = [[1, 1], [5], [3], [1]]
    col_clues = [[1], [2, 1], [1, 1, 1], [2, 1], [99]]  # 列4が間違い
    assert check_solution(grid, row_clues, col_clues) is False
