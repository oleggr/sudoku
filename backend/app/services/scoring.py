"""Расчёт очков за завершённую игру (только сервер)."""

from __future__ import annotations

from app.models import Difficulty

BASE_SCORE: dict[Difficulty, int] = {
    Difficulty.easy: 1200,
    Difficulty.medium: 2000,
    Difficulty.hard: 3000,
    Difficulty.expert: 4500,
}


def compute_score(
    difficulty: Difficulty,
    elapsed_seconds: int,
    mistakes: int,
    hints_used: int,
) -> int:
    """
    Чем выше база сложности — тем больше потенциал очков.
    Штрафы: время (~каждые 30 с), ошибки, подсказки.
    """
    base = BASE_SCORE[difficulty]
    time_penalty = max(0, elapsed_seconds) // 30
    mistake_penalty = max(0, mistakes) * 180
    hint_penalty = max(0, hints_used) * 120
    raw = base - time_penalty - mistake_penalty - hint_penalty
    return max(50, int(raw))
