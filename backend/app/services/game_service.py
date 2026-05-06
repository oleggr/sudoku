"""Операции с игрой: сетка, ходы, подсказки, завершение."""

from __future__ import annotations

import json
import random
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Difficulty, Game, GameStatus, User
from app.services.scoring import compute_score
from app.sudoku.gen import generate_puzzle, grid_to_jsonable, jsonable_to_grid


def _dump_grid(grid: list[list[int | None]]) -> str:
    return json.dumps(grid, ensure_ascii=False)


def _load_int_grid(s: str) -> list[list[int]]:
    data = json.loads(s)
    return jsonable_to_grid(data)


def _load_user_grid(s: str) -> list[list[int | None]]:
    data = json.loads(s)
    out: list[list[int | None]] = []
    for row in data:
        out.append([None if v is None else int(v) for v in row])
    return out


def empty_user_grid() -> list[list[int | None]]:
    return [[None for _ in range(9)] for _ in range(9)]


def start_game(db: Session, user: User, difficulty: Difficulty) -> Game:
    puzzle, solution = generate_puzzle(difficulty)
    game = Game(
        user_id=user.id,
        difficulty=difficulty,
        status=GameStatus.active,
        puzzle_json=json.dumps(grid_to_jsonable(puzzle), ensure_ascii=False),
        solution_json=json.dumps(grid_to_jsonable(solution), ensure_ascii=False),
        user_grid_json=_dump_grid(empty_user_grid()),
        mistakes=0,
        hints_used=0,
    )
    db.add(game)
    db.commit()
    db.refresh(game)
    return game


def get_game_or_404(db: Session, game_id: int, user_id: int) -> Game:
    game = db.query(Game).filter(Game.id == game_id, Game.user_id == user_id).first()
    if game is None:
        raise LookupError("Игра не найдена")
    return game


def game_to_state(game: Game) -> dict:
    puzzle = _load_int_grid(game.puzzle_json)
    solution = _load_int_grid(game.solution_json)
    user_grid = _load_user_grid(game.user_grid_json)
    errors_grid: list[list[bool]] = []
    for r in range(9):
        row_err: list[bool] = []
        for c in range(9):
            if puzzle[r][c] != 0:
                row_err.append(False)
                continue
            v = user_grid[r][c]
            row_err.append(v is not None and v != solution[r][c])
        errors_grid.append(row_err)
    return {
        "id": game.id,
        "difficulty": game.difficulty,
        "status": game.status,
        "puzzle": puzzle,
        "user_grid": user_grid,
        "errors_grid": errors_grid,
        "mistakes": game.mistakes,
        "hints_used": game.hints_used,
        "started_at": game.started_at,
    }


def set_cell(db: Session, game: Game, row: int, col: int, value: int) -> Game:
    if game.status != GameStatus.active:
        raise ValueError("Игра не активна")

    puzzle = _load_int_grid(game.puzzle_json)
    solution = _load_int_grid(game.solution_json)
    user_grid = _load_user_grid(game.user_grid_json)

    if puzzle[row][col] != 0:
        raise ValueError("Клетка задана условием")

    if value == 0:
        user_grid[row][col] = None
        game.user_grid_json = _dump_grid(user_grid)
        db.add(game)
        db.commit()
        db.refresh(game)
        return game

    if solution[row][col] == value:
        user_grid[row][col] = value
        game.user_grid_json = _dump_grid(user_grid)
    else:
        user_grid[row][col] = value
        game.mistakes += 1
        game.user_grid_json = _dump_grid(user_grid)
        if game.mistakes >= 3:
            game.status = GameStatus.lost
            game.completed_at = datetime.utcnow()

    db.add(game)
    db.commit()
    db.refresh(game)
    return game


def apply_hint(db: Session, game: Game) -> tuple[int, int, int]:
    if game.status != GameStatus.active:
        raise ValueError("Игра не активна")
    if game.hints_used >= 3:
        raise ValueError("Подсказки закончились")

    puzzle = _load_int_grid(game.puzzle_json)
    solution = _load_int_grid(game.solution_json)
    user_grid = _load_user_grid(game.user_grid_json)

    candidates: list[tuple[int, int]] = []
    for r in range(9):
        for c in range(9):
            if puzzle[r][c] != 0:
                continue
            if user_grid[r][c] == solution[r][c]:
                continue
            candidates.append((r, c))
    if not candidates:
        raise ValueError("Нет клеток для подсказки")

    r, c = random.choice(candidates)
    v = solution[r][c]
    user_grid[r][c] = v
    game.hints_used += 1
    game.user_grid_json = _dump_grid(user_grid)
    db.add(game)
    db.commit()
    db.refresh(game)
    return r, c, v


def _is_complete(puzzle: list[list[int]], solution: list[list[int]], user_grid: list[list[int | None]]) -> bool:
    for r in range(9):
        for c in range(9):
            if puzzle[r][c] != 0:
                if puzzle[r][c] != solution[r][c]:
                    return False
            else:
                if user_grid[r][c] != solution[r][c]:
                    return False
    return True


def finish_game(db: Session, game: Game, elapsed_seconds: int) -> Game:
    if game.status != GameStatus.active:
        raise ValueError("Игра не активна")

    puzzle = _load_int_grid(game.puzzle_json)
    solution = _load_int_grid(game.solution_json)
    user_grid = _load_user_grid(game.user_grid_json)

    if not _is_complete(puzzle, solution, user_grid):
        raise ValueError("Головоломка ещё не решена")

    score = compute_score(game.difficulty, elapsed_seconds, game.mistakes, game.hints_used)
    game.status = GameStatus.won
    game.completed_at = datetime.utcnow()
    game.elapsed_seconds = elapsed_seconds
    game.score = score
    db.add(game)
    db.commit()
    db.refresh(game)
    return game
