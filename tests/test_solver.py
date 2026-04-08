from solver import generate_possible_lines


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
