import json
import os
import time as time_mod
from pathlib import Path

import pytest

from solver import generate_possible_lines, solve_line, solve_picross
from tests.helpers import check_solution

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)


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


# --- solve_picross tests ---


def test_solve_picross_4x5():
    """4x5 の簡単なピクロスを解く"""
    row_clues = [[1, 1], [5], [3], [1]]
    col_clues = [[1], [3], [3], [3], [1]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
    assert result.status == "solved"
    assert check_solution(result.grid, row_clues, col_clues)


def test_solve_picross_5x5():
    """5x5 のピクロスを解く"""
    # 期待解:
    #   1 1 0 1 1   → [2,2]
    #   1 0 0 0 1   → [1,1]
    #   1 0 0 0 1   → [1,1]
    #   1 0 0 0 1   → [1,1]
    #   1 1 0 1 1   → [2,2]
    # 列: [5],[2,2],[0],[2,2],[5]
    row_clues = [[2, 2], [1, 1], [1, 1], [1, 1], [2, 2]]
    col_clues = [[5], [1, 1], [0], [1, 1], [5]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
    assert result.status == "solved"
    assert check_solution(result.grid, row_clues, col_clues)


def test_solve_picross_unsat():
    """矛盾するヒントはunsatを返す"""
    row_clues = [[5], [0], [0], [0], [0]]
    col_clues = [[0], [0], [0], [0], [0]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
    assert result.status == "unsat"


def test_solve_picross_timeout():
    """タイムアウトした場合はtimeoutを返す（fake timer使用）"""
    row_clues = [[2, 2], [1, 1], [1, 1], [1, 1], [2, 2]]
    col_clues = [[5], [2, 2], [0], [2, 2], [5]]
    call_count = 0
    def fake_time():
        nonlocal call_count
        call_count += 1
        return call_count * 100.0
    result = solve_picross(row_clues, col_clues, timeout=1.0, time_fn=fake_time)
    assert result is not None
    assert result.status == "timeout"


# --- パフォーマンス acceptance テスト ---


def test_solve_picross_10x10():
    """10x10 のピクロスが1秒以内に解けることを確認"""
    data = load_fixture("puzzle_10x10.json")
    start = time_mod.time()
    result = solve_picross(data["row_clues"], data["col_clues"])
    elapsed = time_mod.time() - start
    assert result.status == "solved"
    assert check_solution(result.grid, data["row_clues"], data["col_clues"])
    assert elapsed < 1.0, f"10x10 took {elapsed:.2f}s, expected < 1s"


def test_solve_picross_20x20():
    """20x20 のピクロスが10秒以内に解けることを確認"""
    fixture_path = FIXTURES_DIR / "puzzle_20x20.json"
    if not fixture_path.exists():
        if os.environ.get("REQUIRE_FIXTURES"):
            pytest.fail("fixture required but not found: puzzle_20x20.json")
        pytest.skip("fixture not found: puzzle_20x20.json")
    data = load_fixture("puzzle_20x20.json")
    start = time_mod.time()
    result = solve_picross(data["row_clues"], data["col_clues"], timeout=10.0)
    elapsed = time_mod.time() - start
    assert result.status == "solved", f"status={result.status}, elapsed={elapsed:.2f}s"
    assert check_solution(result.grid, data["row_clues"], data["col_clues"])
    assert elapsed < 10.0, f"20x20 took {elapsed:.2f}s, expected < 10s"


def test_solve_picross_50x50():
    """50x50 のピクロスが30秒以内に解けることを確認"""
    fixture_path = FIXTURES_DIR / "puzzle_50x50.json"
    if not fixture_path.exists():
        if os.environ.get("REQUIRE_FIXTURES"):
            pytest.fail("fixture required but not found: puzzle_50x50.json")
        pytest.skip("fixture not found: puzzle_50x50.json")
    data = load_fixture("puzzle_50x50.json")
    start = time_mod.time()
    result = solve_picross(data["row_clues"], data["col_clues"], timeout=30.0)
    elapsed = time_mod.time() - start
    assert result.status == "solved", f"status={result.status}, elapsed={elapsed:.2f}s"
    assert check_solution(result.grid, data["row_clues"], data["col_clues"])
    assert elapsed < 30.0, f"50x50 took {elapsed:.2f}s, expected < 30s"
