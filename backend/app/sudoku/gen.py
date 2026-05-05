"""Процедурная генерация судоку 9×9 с ровно одним решением."""

from __future__ import annotations

import copy
import random
from typing import Literal

from app.models import Difficulty

Grid = list[list[int]]

DIFFICULTY_BOUNDS: dict[Difficulty, tuple[int, int]] = {
    # Диапазон числа подсказок (ненулевых клеток) в головоломке
    Difficulty.easy: (40, 46),
    Difficulty.medium: (32, 38),
    Difficulty.hard: (26, 32),
    Difficulty.expert: (21, 26),
}


def _is_valid(board: Grid, row: int, col: int, num: int) -> bool:
    for c in range(9):
        if c != col and board[row][c] == num:
            return False
    for r in range(9):
        if r != row and board[r][col] == num:
            return False
    br, bc = 3 * (row // 3), 3 * (col // 3)
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if (r, c) != (row, col) and board[r][c] == num:
                return False
    return True


def _find_empty(board: Grid) -> tuple[int, int] | None:
    """
    Следующая пустая клетка (MRV).
    None — доска заполнена.
    (-1, -1) — есть пустая клетка без допустимых цифр (противоречие).
    """
    best: tuple[int, int, int] | None = None
    for r in range(9):
        for c in range(9):
            if board[r][c] != 0:
                continue
            opts = 0
            for n in range(1, 10):
                if _is_valid(board, r, c, n):
                    opts += 1
            if opts == 0:
                return (-1, -1)
            if best is None or opts < best[2]:
                best = (r, c, opts)
    if best is None:
        return None
    return best[0], best[1]


def _solve_first(board: Grid) -> bool:
    """Находит одно решение (DFS с MRV). Возвращает True, если решение найдено."""
    cell = _find_empty(board)
    if cell is None:
        return True
    r, c = cell
    if r == -1:
        return False
    nums = list(range(1, 10))
    random.shuffle(nums)
    for n in nums:
        if _is_valid(board, r, c, n):
            board[r][c] = n
            if _solve_first(board):
                return True
            board[r][c] = 0
    return False


def generate_full_board() -> Grid:
    board: Grid = [[0] * 9 for _ in range(9)]
    if not _solve_first(board):
        raise RuntimeError("Не удалось сгенерировать полную доску")
    return board


def _count_solutions(board: Grid, limit: int = 2) -> int:
    """Подсчёт решений до limit (для проверки единственности достаточно limit=2)."""
    cell = _find_empty(board)
    if cell is None:
        return 1
    r, c = cell
    if r == -1:
        return 0
    count = 0
    for n in range(1, 10):
        if _is_valid(board, r, c, n):
            board[r][c] = n
            count += _count_solutions(board, limit)
            board[r][c] = 0
            if count >= limit:
                return count
    return count


def has_unique_solution(puzzle: Grid) -> bool:
    b = copy.deepcopy(puzzle)
    return _count_solutions(b, limit=2) == 1


def _count_givens(puzzle: Grid) -> int:
    return sum(1 for r in range(9) for c in range(9) if puzzle[r][c] != 0)


def generate_puzzle(difficulty: Difficulty, rng: random.Random | None = None) -> tuple[Grid, Grid]:
    """
    Возвращает (puzzle, solution), где puzzle — 0 для пустых клеток,
    solution — полностью заполненная корректная доска.
    """
    rng = rng or random.Random()
    low, high = DIFFICULTY_BOUNDS[difficulty]

    for _ in range(80):
        solution = generate_full_board()
        puzzle = copy.deepcopy(solution)
        target = rng.randint(low, high)
        cells = [(r, c) for r in range(9) for c in range(9)]
        rng.shuffle(cells)

        for r, c in cells:
            if _count_givens(puzzle) <= target:
                break
            backup = puzzle[r][c]
            puzzle[r][c] = 0
            if not has_unique_solution(puzzle):
                puzzle[r][c] = backup

        attempts = 0
        while _count_givens(puzzle) > high and attempts < 800:
            attempts += 1
            removable = [(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0]
            if not removable:
                break
            r, c = rng.choice(removable)
            backup = puzzle[r][c]
            puzzle[r][c] = 0
            if not has_unique_solution(puzzle):
                puzzle[r][c] = backup

        g = _count_givens(puzzle)
        if low <= g <= high:
            return puzzle, solution

    raise RuntimeError("Не удалось сгенерировать головоломку за отведённое число попыток")


def grid_to_jsonable(grid: Grid) -> list[list[int]]:
    return [row[:] for row in grid]


def jsonable_to_grid(data: list[list[int]]) -> Grid:
    if len(data) != 9 or any(len(row) != 9 for row in data):
        raise ValueError("Ожидается сетка 9×9")
    return [list(map(int, row)) for row in data]
