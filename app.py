from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from solver import solve_picross
from validation import validate_puzzle

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


class PuzzleRequest(BaseModel):
    row_clues: list[list[int]]
    col_clues: list[list[int]]


@app.post("/solve")
async def solve(puzzle: PuzzleRequest):
    err = validate_puzzle(puzzle.row_clues, puzzle.col_clues)
    if err:
        return JSONResponse(
            status_code=400,
            content={"status": "invalid", "error": err, "grid": None},
        )

    result = solve_picross(puzzle.row_clues, puzzle.col_clues)
    return {"status": result.status, "grid": result.grid}
