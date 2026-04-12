# Pikros — ピクロスソルバー

ピクロス（ノノグラム）パズルを解くWebアプリ + CLIツール。

## コマンド

- サーバー起動: `.venv/bin/uvicorn app:app --reload`
- テスト実行: `.venv/bin/python -m pytest tests/ -x -q`
- CLI実行: `.venv/bin/python cli.py <puzzle.json>`

## 画像からパズルを解く

ピクロス画像を受け取った場合は `AGENTS.md` の手順に従って:
1. 画像からヒント数字を読み取る
2. JSONファイルを作成する
3. `cli.py` で実行する
