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
