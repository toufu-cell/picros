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
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/solve", json={
            "row_clues": [[]],
            "col_clues": [[1]],
        })
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "invalid"
