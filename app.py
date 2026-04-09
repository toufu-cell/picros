from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from solver import solve_picross

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


class PuzzleRequest(BaseModel):
    row_clues: list[list[int]]
    col_clues: list[list[int]]


def validate_clues(clues: list[int]) -> str | None:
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

    if rows > 50 or cols > 50 or rows < 1 or cols < 1:
        return JSONResponse(
            status_code=400,
            content={"status": "invalid", "error": "サイズは1〜50の範囲で指定してください", "grid": None},
        )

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
