from __future__ import annotations

import random

import pytest

from app.models import Difficulty
from app.sudoku.gen import (
    DIFFICULTY_BOUNDS,
    generate_full_board,
    generate_puzzle,
    has_unique_solution,
    jsonable_to_grid,
)


def test_full_board_is_valid() -> None:
    b = generate_full_board()
    assert len(b) == 9
    assert all(len(row) == 9 for row in b)
    assert all(1 <= x <= 9 for row in b for x in row)
    # нет пустых
    assert all(x != 0 for row in b for x in row)


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_puzzle_unique_and_bounds(difficulty: Difficulty) -> None:
    rng = random.Random(42)
    puzzle, solution = generate_puzzle(difficulty, rng=rng)
    low, high = DIFFICULTY_BOUNDS[difficulty]
    givens = sum(1 for r in range(9) for c in range(9) if puzzle[r][c] != 0)
    assert low <= givens <= high
    assert has_unique_solution(puzzle)
    for r in range(9):
        for c in range(9):
            if puzzle[r][c] != 0:
                assert puzzle[r][c] == solution[r][c]


def test_jsonable_roundtrip() -> None:
    data = [[0 if c > 0 else 5 for c in range(9)] for _ in range(9)]
    g = jsonable_to_grid(data)
    assert g[0][0] == 5
