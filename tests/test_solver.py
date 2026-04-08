from solver import generate_possible_lines, solve_line


def test_generate_simple():
    """ヒント[2] ライン長5 → 4パターン"""
    results = generate_possible_lines([2], 5)
    assert len(results) == 4
    assert [1, 1, 0, 0, 0] in results
    assert [0, 1, 1, 0, 0] in results
    assert [0, 0, 1, 1, 0] in results
    assert [0, 0, 0, 1, 1] in results


def test_generate_multiple_clues():
    """ヒント[1,1] ライン長5 → 6パターン"""
    results = generate_possible_lines([1, 1], 5)
    assert len(results) == 6
    expected = [
        [1, 0, 1, 0, 0],
        [1, 0, 0, 1, 0],
        [1, 0, 0, 0, 1],
        [0, 1, 0, 1, 0],
        [0, 1, 0, 0, 1],
        [0, 0, 1, 0, 1],
    ]
    for e in expected:
        assert e in results


def test_generate_full():
    """ヒント[5] ライン長5 → 1パターンのみ"""
    results = generate_possible_lines([5], 5)
    assert results == [[1, 1, 1, 1, 1]]


def test_generate_empty():
    """ヒント[0] ライン長5 → 全部0の1パターン"""
    results = generate_possible_lines([0], 5)
    assert results == [[0, 0, 0, 0, 0]]


def test_generate_no_fit():
    """ヒント[3,3] ライン長5 → 収まらない → 空リスト"""
    results = generate_possible_lines([3, 3], 5)
    assert results == []


# --- solve_line tests ---


def test_solve_line_full():
    """ヒント[5] ライン長5 → 全セル黒"""
    result = solve_line([5], [-1, -1, -1, -1, -1])
    assert result == [1, 1, 1, 1, 1]


def test_solve_line_center_determined():
    """ヒント[3] ライン長5 → 中央が確定"""
    result = solve_line([3], [-1, -1, -1, -1, -1])
    assert result[2] == 1  # 中央は必ず黒
    assert result[0] == -1  # 端は未確定
    assert result[4] == -1


def test_solve_line_with_known():
    """既知セルで候補が絞られる"""
    result = solve_line([2], [1, 1, -1, -1, -1])
    assert result == [1, 1, 0, 0, 0]


def test_solve_line_contradiction():
    """矛盾する場合はNoneを返す"""
    result = solve_line([5], [0, -1, -1, -1, -1])
    assert result is None


def test_solve_line_empty():
    """ヒント[0] → 全セル白"""
    result = solve_line([0], [-1, -1, -1, -1, -1])
    assert result == [0, 0, 0, 0, 0]


def test_solve_line_large():
    """50セルのラインでも高速に動作する"""
    known = [-1] * 50
    result = solve_line([15, 15, 15], known)
    assert result is not None
    assert any(c != -1 for c in result)
