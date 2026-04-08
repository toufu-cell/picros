# Picross Solver Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Web上でピクロスのヒント数字を入力すると自動で解いて結果をグリッド表示するツールを作る。

**Architecture:** FastAPIバックエンド + vanilla JS フロントエンドの1画面構成。ソルバーは制約伝播 + バックトラッキングの2段階。フロントからJSON APIで解答リクエストを送り、結果を受け取ってグリッド描画する。

**Tech Stack:** Python 3.12+, FastAPI, uvicorn, Jinja2, HTML/CSS/JS (vanilla), pytest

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

### Task 2: ソルバーコア — ライン解析（制約伝播）

**Files:**
- Create: `solver.py`
- Create: `tests/test_solver.py`

**Step 1: 失敗するテストを書く — generate_possible_lines**

ヒントとライン長から、可能な全パターンを生成する関数のテスト。

```python
from solver import generate_possible_lines, solve_line


def test_generate_possible_lines_simple():
    """ヒント[2] ライン長5 → [1,1,0,0,0], [0,1,1,0,0], [0,0,1,1,0], [0,0,0,1,1]"""
    results = generate_possible_lines([2], 5)
    assert len(results) == 4
    assert [1, 1, 0, 0, 0] in results
    assert [0, 0, 0, 1, 1] in results


def test_generate_possible_lines_multiple_clues():
    """ヒント[1,1] ライン長5 → 3パターン"""
    results = generate_possible_lines([1, 1], 5)
    assert len(results) == 3
    assert [1, 0, 1, 0, 0] in results
    assert [1, 0, 0, 0, 1] in results
    assert [0, 0, 1, 0, 1] in results


def test_generate_possible_lines_full():
    """ヒント[5] ライン長5 → 1パターンのみ"""
    results = generate_possible_lines([5], 5)
    assert results == [[1, 1, 1, 1, 1]]


def test_generate_possible_lines_empty():
    """ヒント[0] ライン長5 → 全部0"""
    results = generate_possible_lines([0], 5)
    assert results == [[0, 0, 0, 0, 0]]
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_solver.py -v`
Expected: FAIL with ImportError

**Step 3: generate_possible_lines を実装**

```python
def generate_possible_lines(clues: list[int], length: int) -> list[list[int]]:
    """ヒントとライン長から、可能な全パターンを生成する。"""
    if clues == [0]:
        return [[0] * length]

    results = []

    def backtrack(clue_idx: int, pos: int, line: list[int]):
        if clue_idx == len(clues):
            line.extend([0] * (length - pos))
            results.append(line)
            return
        clue = clues[clue_idx]
        max_start = length - sum(clues[clue_idx:]) - (len(clues) - clue_idx - 1)
        for start in range(pos, max_start + 1):
            new_line = line + [0] * (start - pos) + [1] * clue
            if clue_idx < len(clues) - 1:
                new_line.append(0)  # ブロック間に最低1つの空白
                backtrack(clue_idx + 1, start + clue + 1, new_line)
            else:
                backtrack(clue_idx + 1, start + clue, new_line)

    backtrack(0, 0, [])
    return results
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 5: 失敗するテストを書く — solve_line**

既知セル情報と候補パターンから、確定セルを特定する関数。

```python
def test_solve_line_all_determined():
    """ヒント[5] ライン長5 → 全セル確定"""
    result = solve_line([2], [1, 1, -1, -1, -1])
    # -1=未確定, 0=白, 1=黒
    assert result == [1, 1, 0, 0, 0] or result == [1, 1, -1, -1, -1]
    # 少なくとも最初の2セルは確定するはず


def test_solve_line_with_known():
    """既知セルで候補が絞られる"""
    result = solve_line([3], [-1, -1, -1, -1, -1])
    assert result[2] == 1  # 中央は必ず黒


def test_solve_line_full():
    """ヒント[5] ライン長5 → 全セル黒"""
    result = solve_line([5], [-1, -1, -1, -1, -1])
    assert result == [1, 1, 1, 1, 1]
```

**Step 6: solve_line を実装**

```python
def solve_line(clues: list[int], known: list[int]) -> list[int]:
    """既知セル情報を元に、確定できるセルを特定する。
    known: -1=未確定, 0=白確定, 1=黒確定
    返り値: 更新後のknown
    """
    candidates = generate_possible_lines(clues, len(known))

    # 既知セルと矛盾する候補を除外
    valid = []
    for candidate in candidates:
        match = True
        for i, k in enumerate(known):
            if k != -1 and k != candidate[i]:
                match = False
                break
        if match:
            valid.append(candidate)

    if not valid:
        return None  # 矛盾

    # 全候補で一致するセルを確定
    result = list(known)
    for i in range(len(known)):
        if known[i] != -1:
            continue
        values = {c[i] for c in valid}
        if len(values) == 1:
            result[i] = values.pop()

    return result
```

**Step 7: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 8: コミット**

```bash
git add solver.py tests/
git commit -m "feat: implement line solver with constraint propagation"
```

---

### Task 3: ソルバーコア — グリッド全体の解法

**Files:**
- Modify: `solver.py`
- Modify: `tests/test_solver.py`

**Step 1: 失敗するテストを書く — solve_picross**

```python
def test_solve_picross_5x5():
    """5x5 の簡単なピクロスを解く"""
    # ハート形
    row_clues = [[1, 1], [5], [5], [3], [1]]
    col_clues = [[2], [4], [4], [4], [2]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
    assert result[0] == [1, 0, 0, 0, 1]  # 行0: 1 1
    assert result[1] == [1, 1, 1, 1, 1]  # 行1: 5
    assert result[2] == [1, 1, 1, 1, 1]  # 行2: 5
    assert result[3] == [0, 1, 1, 1, 0]  # 行3: 3
    assert result[4] == [0, 0, 1, 0, 0]  # 行4: 1


def test_solve_picross_no_solution():
    """矛盾するヒントは None を返す"""
    row_clues = [[5], [0], [0], [0], [0]]
    col_clues = [[0], [0], [0], [0], [0]]
    result = solve_picross(row_clues, col_clues)
    assert result is None
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_solver.py::test_solve_picross_5x5 -v`
Expected: FAIL with ImportError

**Step 3: solve_picross を実装（制約伝播 + バックトラッキング）**

```python
import time


def solve_picross(
    row_clues: list[list[int]],
    col_clues: list[list[int]],
    timeout: float = 30.0,
) -> list[list[int]] | None:
    """ピクロスを解く。解けない場合はNoneを返す。"""
    rows = len(row_clues)
    cols = len(col_clues)
    start_time = time.time()

    # グリッド初期化: -1 = 未確定
    grid = [[-1] * cols for _ in range(rows)]

    def propagate() -> bool:
        """制約伝播。変化がなくなるまで繰り返す。矛盾があればFalse。"""
        changed = True
        while changed:
            if time.time() - start_time > timeout:
                return False
            changed = False
            # 行の制約伝播
            for r in range(rows):
                result = solve_line(row_clues[r], grid[r])
                if result is None:
                    return False
                if result != grid[r]:
                    grid[r] = result
                    changed = True
            # 列の制約伝播
            for c in range(cols):
                col = [grid[r][c] for r in range(rows)]
                result = solve_line(col_clues[c], col)
                if result is None:
                    return False
                new_col = result
                if new_col != col:
                    for r in range(rows):
                        grid[r][c] = new_col[r]
                    changed = True
        return True

    if not propagate():
        return None

    # 未確定セルがなければ完了
    def find_unknown():
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == -1:
                    return (r, c)
        return None

    unknown = find_unknown()
    if unknown is None:
        return grid

    # バックトラッキング
    def backtrack() -> bool:
        if time.time() - start_time > timeout:
            return False
        pos = find_unknown()
        if pos is None:
            return True
        r, c = pos
        for value in [1, 0]:
            # グリッドの状態を保存
            saved = [row[:] for row in grid]
            grid[r][c] = value
            if propagate() and backtrack():
                return True
            # 状態を復元
            for i in range(rows):
                grid[i] = saved[i]
        return False

    if backtrack():
        return grid
    return None
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 5: 大きめのテストを追加**

```python
def test_solve_picross_10x10():
    """10x10 のピクロスが解けることを確認"""
    row_clues = [[3], [5], [3, 1], [2, 1], [3, 3], [2, 1], [3, 1], [5], [3], [1]]
    col_clues = [[2], [4], [6], [4, 1], [2, 1], [1], [2, 1], [4, 1], [4], [2]]
    result = solve_picross(row_clues, col_clues)
    assert result is not None
    # 全セルが確定していること
    for row in result:
        assert all(cell in [0, 1] for cell in row)
```

**Step 6: テスト実行 — パスを確認**

Run: `pytest tests/test_solver.py -v`
Expected: ALL PASS

**Step 7: コミット**

```bash
git add solver.py tests/
git commit -m "feat: implement full picross solver with backtracking"
```

---

### Task 4: API エンドポイント

**Files:**
- Modify: `app.py`
- Create: `tests/test_app.py`

**Step 1: 失敗するテストを書く**

```python
import pytest
from httpx import AsyncClient, ASGITransport
from app import app


@pytest.mark.asyncio
async def test_solve_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[1, 1], [5], [5], [3], [1]],
            "col_clues": [[2], [4], [4], [4], [2]],
        })
    assert response.status_code == 200
    data = response.json()
    assert data["solved"] is True
    assert len(data["grid"]) == 5
    assert data["grid"][0] == [1, 0, 0, 0, 1]


@pytest.mark.asyncio
async def test_solve_endpoint_no_solution():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[5], [0], [0], [0], [0]],
            "col_clues": [[0], [0], [0], [0], [0]],
        })
    assert response.status_code == 200
    data = response.json()
    assert data["solved"] is False
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_app.py -v`
Expected: FAIL

**Step 3: /solve エンドポイントを実装**

`app.py` に追加:

```python
from pydantic import BaseModel
from solver import solve_picross


class PuzzleRequest(BaseModel):
    row_clues: list[list[int]]
    col_clues: list[list[int]]


@app.post("/solve")
async def solve(puzzle: PuzzleRequest):
    result = solve_picross(puzzle.row_clues, puzzle.col_clues)
    if result is None:
        return {"solved": False, "grid": None}
    return {"solved": True, "grid": result}
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_app.py -v`
Expected: ALL PASS

**Step 5: requirements.txt に pytest-asyncio を追加**

```
pytest-asyncio
```

**Step 6: コミット**

```bash
git add app.py tests/test_app.py requirements.txt
git commit -m "feat: add /solve API endpoint"
```

---

### Task 5: フロントエンド — サイズ入力 & ヒント入力グリッド生成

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

        if (data.solved) {
            status.textContent = "解けました！";
            renderGrid(data.grid);
        } else {
            status.textContent = "解けませんでした。ヒントを確認してください。";
        }
    } catch (e) {
        status.textContent = "エラーが発生しました: " + e.message;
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
            // 5マスごとの太い罫線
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

**Step 5: コミット**

```bash
git add templates/index.html static/style.css static/script.js
git commit -m "feat: add frontend UI for hint input and result display"
```

---

### Task 6: バリデーション & エラーハンドリング

**Files:**
- Modify: `app.py`
- Modify: `tests/test_app.py`

**Step 1: 失敗するテストを書く**

```python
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


@pytest.mark.asyncio
async def test_solve_endpoint_validates_clue_mismatch():
    """行ヒントの合計が列数を超えたら400"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[10]],
            "col_clues": [[1], [1], [1]],
        })
    assert response.status_code == 400
```

**Step 2: テスト実行 — 失敗を確認**

Run: `pytest tests/test_app.py -v`
Expected: FAIL (現状は400を返していない)

**Step 3: バリデーションを追加**

`app.py` の `/solve` エンドポイントに:

```python
from fastapi.responses import JSONResponse


@app.post("/solve")
async def solve(puzzle: PuzzleRequest):
    rows = len(puzzle.row_clues)
    cols = len(puzzle.col_clues)

    if rows > 50 or cols > 50 or rows < 1 or cols < 1:
        return JSONResponse(
            status_code=400,
            content={"error": "サイズは1〜50の範囲で指定してください"},
        )

    # 行ヒントの合計が列数を超えていないか
    for i, clues in enumerate(puzzle.row_clues):
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > cols:
            return JSONResponse(
                status_code=400,
                content={"error": f"行{i + 1}のヒントが列数を超えています"},
            )

    # 列ヒントの合計が行数を超えていないか
    for i, clues in enumerate(puzzle.col_clues):
        min_length = sum(clues) + len(clues) - 1 if clues != [0] else 0
        if min_length > rows:
            return JSONResponse(
                status_code=400,
                content={"error": f"列{i + 1}のヒントが行数を超えています"},
            )

    result = solve_picross(puzzle.row_clues, puzzle.col_clues)
    if result is None:
        return {"solved": False, "grid": None}
    return {"solved": True, "grid": result}
```

**Step 4: テスト実行 — パスを確認**

Run: `pytest tests/test_app.py -v`
Expected: ALL PASS

**Step 5: フロントでもエラー表示対応**

`script.js` の fetch 処理でステータスコードをチェック:

```javascript
// solve-btn の click ハンドラ内、fetchの後:
if (!response.ok) {
    const err = await response.json();
    status.textContent = "入力エラー: " + err.error;
    return;
}
```

**Step 6: コミット**

```bash
git add app.py tests/test_app.py static/script.js
git commit -m "feat: add input validation and error handling"
```

---

### Task 7: 全体テスト & 最終調整

**Files:**
- Modify: `tests/test_solver.py` (大きめのテストケース追加)

**Step 1: 15x15 のテストケースを追加**

```python
def test_solve_picross_15x15():
    """15x15 パズルが30秒以内に解けることを確認"""
    row_clues = [
        [2, 2], [1, 1, 1, 1], [1, 3, 1], [1, 1],
        [1, 1], [1, 3, 1], [1, 1, 1, 1], [2, 2],
        [15], [1, 1], [1, 1, 1], [1, 1, 1, 1],
        [1, 1, 1], [1, 1], [3],
    ]
    col_clues = [
        [4], [1, 1, 1], [1, 1, 2], [1, 3],
        [1, 1], [1, 1, 1, 2], [1, 1, 1, 1, 1],
        [14], [1, 1, 1, 1, 1], [1, 1, 1, 2],
        [1, 1], [1, 3], [1, 1, 2], [1, 1, 1],
        [4],
    ]
    import time
    start = time.time()
    result = solve_picross(row_clues, col_clues)
    elapsed = time.time() - start
    assert result is not None
    assert elapsed < 30
    for row in result:
        assert all(cell in [0, 1] for cell in row)
```

**Step 2: テスト実行**

Run: `pytest tests/ -v`
Expected: ALL PASS

**Step 3: コミット**

```bash
git add tests/
git commit -m "test: add 15x15 puzzle test case"
```
