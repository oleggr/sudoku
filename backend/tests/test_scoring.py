from __future__ import annotations

from app.models import Difficulty
from app.services.scoring import compute_score


def test_score_positive_and_difficulty_order() -> None:
    s_easy = compute_score(Difficulty.easy, 10, 0, 0)
    s_expert = compute_score(Difficulty.expert, 10, 0, 0)
    assert s_easy > 0 and s_expert > 0
    assert s_expert > s_easy


def test_penalties_reduce_score() -> None:
    base = compute_score(Difficulty.medium, 60, 0, 0)
    with_mistakes = compute_score(Difficulty.medium, 60, 2, 0)
    with_hints = compute_score(Difficulty.medium, 60, 0, 2)
    with_time = compute_score(Difficulty.medium, 6000, 0, 0)
    assert with_mistakes < base
    assert with_hints < base
    assert with_time < base
