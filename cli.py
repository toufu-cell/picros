import argparse
import json
import sys

from solver import solve_picross
from validation import validate_puzzle


def format_grid(grid: list[list[int]]) -> str:
    lines = []
    for row in grid:
        lines.append(" ".join("■" if cell == 1 else "□" for cell in row))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="ピクロスソルバー CLI")
    parser.add_argument("file", help="パズル定義のJSONファイルパス")
    args = parser.parse_args()

    try:
        with open(args.file, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません: {args.file}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"エラー: JSONの解析に失敗しました: {e}", file=sys.stderr)
        sys.exit(1)

    row_clues = data.get("row_clues")
    col_clues = data.get("col_clues")

    if row_clues is None or col_clues is None:
        print("エラー: JSONに row_clues と col_clues が必要です", file=sys.stderr)
        sys.exit(1)

    err = validate_puzzle(row_clues, col_clues)
    if err:
        print(f"エラー: {err}", file=sys.stderr)
        sys.exit(1)

    result = solve_picross(row_clues, col_clues)

    if result.status == "solved":
        rows = len(row_clues)
        cols = len(col_clues)
        print(f"ステータス: solved ({rows}x{cols})")
        print(format_grid(result.grid))
    elif result.status == "unsat":
        print("ステータス: 解なし")
    elif result.status == "timeout":
        print("ステータス: タイムアウト")


if __name__ == "__main__":
    main()
