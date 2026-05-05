from __future__ import annotations

import json

import pytest
from starlette.testclient import TestClient

from app.models import Difficulty


def _login(c: TestClient, name: str = "pytest_user") -> None:
    r = c.post("/api/auth/login", json={"username": name})
    assert r.status_code == 200, r.text


def _load_grid(s: str) -> list[list[int]]:
    return json.loads(s)


def test_auth_and_me(client: TestClient) -> None:
    r = client.get("/api/auth/me")
    assert r.status_code == 401

    _login(client, "alice")
    r = client.get("/api/auth/me")
    assert r.status_code == 200
    data = r.json()
    assert data["username"] == "alice"
    assert data["total_score"] == 0
    assert data["weekly_score"] == 0


def test_game_win_flow(client: TestClient) -> None:
    _login(client, "bob")
    r = client.post("/api/games", json={"difficulty": Difficulty.easy.value})
    assert r.status_code == 200
    game_id = r.json()["id"]
    puzzle = r.json()["puzzle"]

    # Подставляем решение с сервера: читаем через подсказки неэффективно — используем finish validation
    # Вместо этого запросим состояние и соберём решение из тестовой БД нельзя без ORM — пройдём finish через ORM hack?
    # Проще: вызвать hint 81 раз нельзя. Используем прямой доступ к БД для чтения solution — не unit style.

    # Завершим игру, заполнив клетки через API: получим solution из БД через внутренний импорт
    from app.database import SessionLocal
    from app.models import Game

    db = SessionLocal()
    try:
        g = db.query(Game).filter(Game.id == game_id).one()
        solution = json.loads(g.solution_json)
    finally:
        db.close()

    for r_i in range(9):
        for c_i in range(9):
            if puzzle[r_i][c_i] == 0:
                v = solution[r_i][c_i]
                rr = client.post(
                    f"/api/games/{game_id}/cell",
                    json={"row": r_i, "col": c_i, "value": v},
                )
                assert rr.status_code == 200, rr.text

    fin = client.post(f"/api/games/{game_id}/finish", json={"elapsed_seconds": 120})
    assert fin.status_code == 200, fin.text
    body = fin.json()
    assert body["status"] == "won"
    assert body["score"] is not None and body["score"] >= 50

    me = client.get("/api/auth/me").json()
    assert me["total_score"] == body["score"]


def test_three_mistakes_lost(client: TestClient) -> None:
    _login(client, "carol")
    r = client.post("/api/games", json={"difficulty": Difficulty.easy.value})
    game_id = r.json()["id"]
    puzzle = r.json()["puzzle"]

    from app.database import SessionLocal
    from app.models import Game

    db = SessionLocal()
    try:
        g = db.query(Game).filter(Game.id == game_id).one()
        solution = json.loads(g.solution_json)
    finally:
        db.close()

    wrong = 1
    for r_i in range(9):
        for c_i in range(9):
            if puzzle[r_i][c_i] == 0:
                correct = solution[r_i][c_i]
                bad = wrong if wrong != correct else (correct % 9) + 1
                rr = client.post(
                    f"/api/games/{game_id}/cell",
                    json={"row": r_i, "col": c_i, "value": bad},
                )
                assert rr.status_code == 200
                if rr.json()["status"] == "lost":
                    assert rr.json()["mistakes"] >= 3
                    return
    pytest.fail("ожидалось поражение после трёх ошибок")
