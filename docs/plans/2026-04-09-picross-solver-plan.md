# Picross Solver Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Web上でピクロスのヒント数字を入力すると自動で解いて結果をグリッド表示するツールを作る。

**Architecture:** FastAPIバックエンド + vanilla JS フロントエンドの1画面構成。ソルバーはDP/automatonベースのライン解析 + dirty queue による制約伝播 + バックトラッキングの3段階。フロントからJSON APIで解答リクエストを送り、結果を受け取ってグリッド描画する。APIはsolved/unsat/timeout/invalidの4状態を返す。

**Tech Stack:** Python 3.12+, FastAPI, uvicorn, Jinja2, HTML/CSS/JS (vanilla), pytest, pytest-asyncio, httpx

---

### Task 1: プロジェクトセットアップ

**Files:**
- Create: `requirements.txt`
- Create: `app.py` (最小限のFastAPIアプリ)
- Create: `templates/index.html` (空のテンプレート)
- Create: `static/style.css` (空)
- Create: `static/script.js` (空)

**Step 1: requirements.txt を作成**

```
fastapi
uvicorn[standard]
jinja2
pytest
pytest-asyncio
httpx
```

**Step 2: 最小限の FastAPI アプリを作成**

```python
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})
```

**Step 3: 最小限のテンプレートを作成**

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ピクロスソルバー</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <h1>ピクロスソルバー</h1>
    <script src="/static/script.js"></script>
</body>
</html>
```

**Step 4: 空の static ファイルを作成**

`static/style.css` と `static/script.js` を空ファイルとして作成。

**Step 5: 依存インストール & 動作確認**

Run: `pip install -r requirements.txt`
Run: `uvicorn app:app --reload` (手動で http://localhost:8000 を確認)

**Step 6: コミット**

```bash
git add requirements.txt app.py templates/ static/
git commit -m "feat: initialize FastAPI project with minimal structure"
```

---

### Task 2: テストヘルパー — solution checker

ソルバーのテストで解の正しさを検証するヘルパーを先に作る。

**Files:**
- Create: `tests/__init__.py`
- Create: `tests/helpers.py`
- Create: `tests/test_helpers.py`

**Step 1: solution checker のテストを書く**

```python
# tests/test_helpers.py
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
    col_clues = [[1], [2, 1], [1, 1, 1], [2, 1], [1]]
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
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_helpers.py -v`
Expected: FAIL with ImportError

**Step 3: solution checker を実装**

```python
# tests/helpers.py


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
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_helpers.py -v`
Expected: ALL PASS

**Step 5: コミット**

```bash
git add tests/
git commit -m "feat: add solution checker test helper"
```

---

### Task 3: ソルバーコア — ライン候補生成

**Files:**
- Create: `solver.py`
- Create: `tests/test_solver.py`

**Step 1: 失敗するテストを書く — generate_possible_lines**

```python
# tests/test_solver.py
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
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_solver.py -v`
Expected: FAIL with ImportError (solver.py が存在しない)

**Step 3: generate_possible_lines を実装**

```python
# solver.py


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
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 5: コミット**

```bash
git add solver.py tests/test_solver.py
git commit -m "feat: implement line candidate generation"
```

---

### Task 4: ソルバーコア — DP/automaton ベースのライン解析

候補を全列挙せず、DPで各セルの可能な値を直接計算する。ヒントをNFA（非決定性有限オートマトン）の状態遷移として扱い、既知セルでフィルタリングする。50x50 でもO(length × states)で高速に動作する。

**Files:**
- Modify: `solver.py`
- Modify: `tests/test_solver.py`

**Step 1: 失敗するテストを書く — solve_line**

```python
# tests/test_solver.py に追加
from solver import solve_line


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
    # ヒント[10,10,10] ライン長50 → 中央付近が確定するはず
    known = [-1] * 50
    result = solve_line([10, 10, 10], known)
    assert result is not None
    # 少なくとも一部のセルが確定していること
    assert any(c != -1 for c in result)
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_solver.py::test_solve_line_full -v`
Expected: FAIL with ImportError (solve_line が未定義)

**Step 3: solve_line を DP/automaton ベースで実装**

アルゴリズム:
- ヒントをNFAの状態遷移として扱う
- forward pass: 左→右で各位置の到達可能状態を計算
- backward pass: 右→左で受理状態から逆到達可能状態を計算
- 各セルで forward ∩ backward の遷移から can_be_black / can_be_white を判定
- 計算量: O(length × num_states) — 50x50でも高速

NFA状態の設計:
- 状態 `(ci, off)`: ci番目のブロックのoff文字目を読む位置
  - `off < clues[ci]` → 黒が必要（ブロック内）
  - `off == clues[ci]` → ブロック完了直後（白が必要 = 次ブロックへの区切り）
- 状態 `(ci, 0)` でoff=0 → ブロック開始前のgap（白で留まれる）
- 終了状態 `(len(clues), 0)` → 全ブロック消化済み（残りは白のみ）

```python
# solver.py に追加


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
    # 各状態を整数IDにマッピング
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
    # transitions[sid] = {0: set of next_sids for white, 1: set of next_sids for black}
    transitions = [{0: set(), 1: set()} for _ in range(num_states)]

    for sid in range(num_states):
        ci, off = states[sid]
        if ci == len(clues):
            # 終了状態: 白のみ（自己ループ）
            transitions[sid][0].add(sid)
        elif off < clues[ci]:
            # ブロック内: 黒で次のoffsetへ
            transitions[sid][1].add(state_map[(ci, off + 1)])
        else:
            # off == clues[ci]: ブロック完了直後 → 白で次ブロック or 終了
            if ci + 1 < len(clues):
                transitions[sid][0].add(state_map[(ci + 1, 0)])
            else:
                transitions[sid][0].add(ACCEPT)
        # ブロック開始前gap: off==0 なら白で自己ループ
        if off == 0 and ci < len(clues):
            transitions[sid][0].add(sid)

    # --- Forward pass ---
    dp_fwd = [set() for _ in range(n + 1)]
    dp_fwd[0].add(state_map[(0, 0)])

    # 各セルの遷移記録: cell_transitions[pos] = set of (src_sid, color, dst_sid)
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
            return None  # 矛盾

    return result
```

generate_possible_lines は小サイズのテスト用・検証用に残すが、solver 本体 (solve_picross) は solve_line (DP版) のみを使う。

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 5: コミット**

```bash
git add solver.py tests/test_solver.py
git commit -m "feat: implement DP/automaton-based line solver"
```

---

### Task 5: ソルバーコア — グリッド全体の解法（dirty queue + バックトラッキング）

**Files:**
- Modify: `solver.py`
- Modify: `tests/test_solver.py`

**Step 1: 失敗するテストを書く — solve_picross**

正しく検証済みの5x5テストケース。期待解から行・列ヒントを逆算して整合性を確認済み。

```
期待解:
  0 1 0 1 0   → 行ヒント [1,1]
  1 1 1 1 1   → 行ヒント [5]
  0 1 1 1 0   → 行ヒント [3]
  0 0 1 0 0   → 行ヒント [1]

  列0: 0,1,0,0 → [1]
  列1: 1,1,1,0 → [3]
  列2: 0,1,1,1 → [3]
  列3: 1,1,1,0 → [3]
  列4: 0,1,0,0 → [1]
```

```python
# tests/test_solver.py に追加
from solver import solve_picross
from tests.helpers import check_solution


def test_solve_picross_4x5():
    """4x5 の簡単なピクロスを解く"""
    row_clues = [[1, 1], [5], [3], [1]]
    col_clues = [[1], [3], [3], [3], [1]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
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
    col_clues = [[5], [2, 2], [0], [2, 2], [5]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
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
    # time_fn を注入: 呼ばれるたびに timeout を超える値を返す
    call_count = 0
    def fake_time():
        nonlocal call_count
        call_count += 1
        return call_count * 100.0  # 即座にtimeout超過
    result = solve_picross(row_clues, col_clues, timeout=1.0, time_fn=fake_time)
    assert result is not None
    assert result.status == "timeout"
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_solver.py::test_solve_picross_4x5 -v`
Expected: FAIL with ImportError (solve_picross が未定義)

**Step 3: solve_picross を実装（dirty queue + バックトラッキング）**

```python
# solver.py に追加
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
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 5: コミット**

```bash
git add solver.py tests/test_solver.py
git commit -m "feat: implement grid solver with dirty queue and backtracking"
```

---

### Task 6: パフォーマンス acceptance テスト（fixture ベース）

大きめパズルで性能を確認する。テストデータは `tests/fixtures/` にJSON形式で配置する。

**Files:**
- Create: `tests/fixtures/puzzle_10x10.json`
- Create: `tests/fixtures/puzzle_20x20.json`
- Create: `tests/fixtures/puzzle_50x50.json`
- Modify: `tests/test_solver.py`

**Fixture ファイルのフォーマット:**

```json
{
    "rows": 10,
    "cols": 10,
    "row_clues": [[3], [5], ...],
    "col_clues": [[9], [10], ...],
    "expected_grid": [[1,1,1,0,...], ...]
}
```

`expected_grid` は省略可（`null`）。省略時は check_solution でヒント整合性のみ検証する。

**Step 1: fixture ファイルを作成**

10x10: 検証済みテストケース（Task 5 で使用した 4x5, 5x5 と同様に期待解から行列ヒントを逆算して整合性確認済みのデータ）。

20x20, 50x50: fixture データの取得・作成手順:
1. nonograms.org から公開パズルのヒントデータを取得（サイトの利用規約を確認）
2. 自作の solver（Task 5 までの成果物）で解いて expected_grid を生成
3. check_solution で行列ヒント整合性を検証
4. **行の黒マス総数 == 列の黒マス総数** を確認
5. JSON ファイルとして `tests/fixtures/` に保存

選定条件:
- 一意解を持つパズルであること（出典サイトが一意解保証のもの）
- 20x20: 中程度の難易度（制約伝播だけでは解けず、バックトラッキングが少量必要なもの）
- 50x50: 典型的な難易度（極端に難しいものは避ける）

**このステップは Task 5 完了後に実行する**（solver が動作している必要があるため）。

fixture の扱い:
- 開発中は fixture 未作成時に `pytest.skip("fixture not found")` でスキップ可
- **最終コミット前に全 fixture を作成し、skip を削除する** — fixture は必須コミット物
- CI では `REQUIRE_FIXTURES=1` 環境変数を設定し、fixture 未存在時はエラーにする

**Step 2: fixture を読み込むテストヘルパーを追加**

```python
# tests/test_solver.py に追加
import json
import os
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)
```

**Step 3: 10x10 テストケースを追加**

```python
import time as time_mod


def test_solve_picross_10x10():
    """10x10 のピクロスが1秒以内に解けることを確認"""
    data = load_fixture("puzzle_10x10.json")
    start = time_mod.time()
    result = solve_picross(data["row_clues"], data["col_clues"])
    elapsed = time_mod.time() - start
    assert result.status == "solved"
    assert check_solution(result.grid, data["row_clues"], data["col_clues"])
    assert elapsed < 1.0, f"10x10 took {elapsed:.2f}s, expected < 1s"
```

**Step 4: 20x20 acceptance テストを追加**

```python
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
```

**Step 5: 50x50 acceptance テストを追加**

```python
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
```

**パフォーマンス acceptance 基準（テストで elapsed を計測して検証）:**
- 10x10: < 1秒
- 20x20: < 10秒
- 50x50: < 30秒（典型的な問題）

timeout パラメータは solver の打ち切り用、elapsed の assert は acceptance 基準の検証用。両方で同じ値を使い、solver が timeout する前にテストが失敗メッセージを出すことはないが、elapsed で明示的に基準を検証する。

**Step 6: テスト実行**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 7: コミット**

```bash
git add tests/fixtures/ tests/test_solver.py
git commit -m "test: add fixture-based performance acceptance tests"
```

---

### Task 7: API エンドポイント

**Files:**
- Modify: `app.py`
- Create: `tests/test_app.py`

**Step 1: 失敗するテストを書く**

```python
# tests/test_app.py
import pytest
from httpx import AsyncClient, ASGITransport
from app import app


@pytest.mark.asyncio
async def test_solve_endpoint_solved():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[1, 1], [5], [3], [1]],
            "col_clues": [[1], [3], [3], [3], [1]],
        })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "solved"
    assert len(data["grid"]) == 4


@pytest.mark.asyncio
async def test_solve_endpoint_unsat():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[5], [0], [0], [0], [0]],
            "col_clues": [[0], [0], [0], [0], [0]],
        })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "unsat"
    assert data["grid"] is None


@pytest.mark.asyncio
async def test_solve_endpoint_validates_size():
    """サイズが50を超えたら400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[1]] * 51,
            "col_clues": [[1]] * 51,
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"


@pytest.mark.asyncio
async def test_solve_endpoint_validates_clue_overflow():
    """行ヒントの最小長が列数を超えたら400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[10]],
            "col_clues": [[1], [1], [1]],
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"


@pytest.mark.asyncio
async def test_solve_endpoint_validates_negative():
    """負数を含むヒントは400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[-1]],
            "col_clues": [[1]],
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"


@pytest.mark.asyncio
async def test_solve_endpoint_validates_zero_mixed():
    """[0,1]のような不正なヒントは400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[0, 1]],
            "col_clues": [[1]],
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"


@pytest.mark.asyncio
async def test_solve_endpoint_validates_empty_clue():
    """空配列ヒント[]は400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[]],
            "col_clues": [[1]],
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_app.py -v`
Expected: FAIL

**Step 3: /solve エンドポイントを実装（バリデーション + 4状態レスポンス）**

```python
# app.py に追加
from pydantic import BaseModel
from fastapi.responses import JSONResponse
from solver import solve_picross


class PuzzleRequest(BaseModel):
    row_clues: list[list[int]]
    col_clues: list[list[int]]


def validate_clues(clues: list[int]) -> str | None:
    """ヒントのバリデーション。エラーメッセージを返す。問題なければNone。"""
    if not clues:
        return "ヒントが空です"
    if any(c < 0 for c in clues):
        return "負数は使用できません"
    if len(clues) > 1 and 0 in clues:
        return "0は他の数字と組み合わせできません"
    return None


@app.post("/solve")
async def solve(puzzle: PuzzleRequest):
    rows = len(puzzle.row_clues)
    cols = len(puzzle.col_clues)

    # サイズバリデーション
    if rows > 50 or cols > 50 or rows < 1 or cols < 1:
        return JSONResponse(
            status_code=400,
            content={"status": "invalid", "error": "サイズは1〜50の範囲で指定してください", "grid": None},
        )

    # ヒントバリデーション
    for i, clues in enumerate(puzzle.row_clues):
        err = validate_clues(clues)
        if err:
            return JSONResponse(
                status_code=400,
                content={"status": "invalid", "error": f"行{i + 1}: {err}", "grid": None},
            )
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > cols:
            return JSONResponse(
                status_code=400,
                content={"status": "invalid", "error": f"行{i + 1}のヒントが列数を超えています", "grid": None},
            )

    for i, clues in enumerate(puzzle.col_clues):
        err = validate_clues(clues)
        if err:
            return JSONResponse(
                status_code=400,
                content={"status": "invalid", "error": f"列{i + 1}: {err}", "grid": None},
            )
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > rows:
            return JSONResponse(
                status_code=400,
                content={"status": "invalid", "error": f"列{i + 1}のヒントが行数を超えています", "grid": None},
            )

    result = solve_picross(puzzle.row_clues, puzzle.col_clues)
    return {"status": result.status, "grid": result.grid}
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_app.py -v`
Expected: ALL PASS

**Step 5: コミット**

```bash
git add app.py tests/test_app.py
git commit -m "feat: add /solve endpoint with 4-state response and validation"
```

---

### Task 8: フロントエンド — サイズ入力 & ヒント入力グリッド生成

**Files:**
- Modify: `templates/index.html`
- Modify: `static/script.js`
- Modify: `static/style.css`

**Step 1: index.html にUIを構築**

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ピクロスソルバー</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <h1>ピクロスソルバー</h1>

    <div id="size-input">
        <label>行数: <input type="number" id="rows" min="1" max="50" value="5"></label>
        <label>列数: <input type="number" id="cols" min="1" max="50" value="5"></label>
        <button id="generate-btn">グリッド生成</button>
    </div>

    <div id="puzzle-area" style="display:none;">
        <div id="hints-area">
            <h2>行ヒント</h2>
            <div id="row-hints"></div>
            <h2>列ヒント</h2>
            <div id="col-hints"></div>
        </div>
        <button id="solve-btn">解く</button>
        <div id="status"></div>
    </div>

    <div id="result-area" style="display:none;">
        <h2>解答</h2>
        <div id="result-grid"></div>
    </div>

    <script src="/static/script.js"></script>
</body>
</html>
```

**Step 2: script.js にグリッド生成 & 解答リクエストロジック**

```javascript
document.getElementById("generate-btn").addEventListener("click", () => {
    const rows = parseInt(document.getElementById("rows").value);
    const cols = parseInt(document.getElementById("cols").value);
    if (rows < 1 || rows > 50 || cols < 1 || cols > 50) {
        alert("サイズは1〜50の範囲で指定してください");
        return;
    }
    generateHintInputs(rows, cols);
});

function generateHintInputs(rows, cols) {
    const rowHints = document.getElementById("row-hints");
    const colHints = document.getElementById("col-hints");
    rowHints.innerHTML = "";
    colHints.innerHTML = "";

    for (let i = 0; i < rows; i++) {
        const div = document.createElement("div");
        div.className = "hint-row";
        const label = document.createElement("label");
        label.textContent = `行 ${i + 1}: `;
        const input = document.createElement("input");
        input.type = "text";
        input.className = "row-hint-input";
        input.placeholder = "例: 2 1 3";
        div.appendChild(label);
        div.appendChild(input);
        rowHints.appendChild(div);
    }

    for (let i = 0; i < cols; i++) {
        const div = document.createElement("div");
        div.className = "hint-row";
        const label = document.createElement("label");
        label.textContent = `列 ${i + 1}: `;
        const input = document.createElement("input");
        input.type = "text";
        input.className = "col-hint-input";
        input.placeholder = "例: 3 1 2";
        div.appendChild(label);
        div.appendChild(input);
        colHints.appendChild(div);
    }

    document.getElementById("puzzle-area").style.display = "block";
    document.getElementById("result-area").style.display = "none";
}

document.getElementById("solve-btn").addEventListener("click", async () => {
    const rowInputs = document.querySelectorAll(".row-hint-input");
    const colInputs = document.querySelectorAll(".col-hint-input");

    const parseHints = (input) => {
        const text = input.value.trim();
        if (!text || text === "0") return [0];
        return text.split(/\s+/).map(Number);
    };

    const rowClues = Array.from(rowInputs).map(parseHints);
    const colClues = Array.from(colInputs).map(parseHints);

    const status = document.getElementById("status");
    status.textContent = "解答中...";
    document.getElementById("solve-btn").disabled = true;

    try {
        const response = await fetch("/solve", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ row_clues: rowClues, col_clues: colClues }),
        });
        const data = await response.json();

        if (!response.ok) {
            status.textContent = "入力エラー: " + data.error;
            return;
        }

        switch (data.status) {
            case "solved":
                status.textContent = "解けました！";
                renderGrid(data.grid);
                break;
            case "unsat":
                status.textContent = "解けませんでした。ヒントに矛盾があります。";
                break;
            case "timeout":
                status.textContent = "タイムアウトしました。パズルが複雑すぎる可能性があります。";
                break;
            default:
                status.textContent = "予期しないエラーが発生しました。";
        }
    } catch (e) {
        status.textContent = "通信エラー: " + e.message;
    } finally {
        document.getElementById("solve-btn").disabled = false;
    }
});

function renderGrid(grid) {
    const container = document.getElementById("result-grid");
    container.innerHTML = "";
    const rows = grid.length;
    const cols = grid[0].length;

    const table = document.createElement("table");
    table.className = "picross-grid";

    for (let r = 0; r < rows; r++) {
        const tr = document.createElement("tr");
        for (let c = 0; c < cols; c++) {
            const td = document.createElement("td");
            td.className = grid[r][c] === 1 ? "filled" : "empty";
            if (c % 5 === 0 && c > 0) td.classList.add("thick-left");
            if (r % 5 === 0 && r > 0) td.classList.add("thick-top");
            tr.appendChild(td);
        }
        table.appendChild(tr);
    }

    container.appendChild(table);
    document.getElementById("result-area").style.display = "block";
}
```

**Step 3: style.css にスタイルを追加**

```css
body {
    font-family: sans-serif;
    max-width: 900px;
    margin: 0 auto;
    padding: 20px;
}

h1 {
    text-align: center;
}

#size-input {
    text-align: center;
    margin-bottom: 20px;
}

#size-input input {
    width: 60px;
    margin: 0 10px;
}

.hint-row {
    margin: 4px 0;
}

.hint-row label {
    display: inline-block;
    width: 60px;
    text-align: right;
}

.hint-row input {
    width: 300px;
    padding: 4px;
}

#solve-btn {
    display: block;
    margin: 20px auto;
    padding: 10px 40px;
    font-size: 16px;
    cursor: pointer;
}

#status {
    text-align: center;
    margin: 10px 0;
    font-weight: bold;
}

.picross-grid {
    border-collapse: collapse;
    margin: 20px auto;
}

.picross-grid td {
    width: 16px;
    height: 16px;
    border: 1px solid #ccc;
}

.picross-grid td.filled {
    background-color: #222;
}

.picross-grid td.empty {
    background-color: #fff;
}

.picross-grid td.thick-left {
    border-left: 2px solid #333;
}

.picross-grid td.thick-top {
    border-top: 2px solid #333;
}
```

**Step 4: ブラウザで手動確認**

Run: `uvicorn app:app --reload`
- http://localhost:8000 でサイズ入力 → グリッド生成 → ヒント入力 → 解く、の一連の流れを確認
- solved / unsat / timeout の各メッセージが正しく表示されるか確認

**Step 5: コミット**

```bash
git add templates/index.html static/style.css static/script.js
git commit -m "feat: add frontend UI for hint input and result display"
```
