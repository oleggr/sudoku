from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.models import Difficulty, GameStatus


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)

    @field_validator("username")
    @classmethod
    def strip_username(cls, v: str) -> str:
        s = v.strip()
        if len(s) < 2:
            raise ValueError("Логин слишком короткий")
        return s


class UserPublic(BaseModel):
    id: int
    username: str

    model_config = {"from_attributes": True}


class UserMe(UserPublic):
    """Профиль с очками для экрана игрока."""

    total_score: int = 0
    weekly_score: int = 0


class StartGameRequest(BaseModel):
    difficulty: Difficulty


class GameStateResponse(BaseModel):
    id: int
    difficulty: Difficulty
    status: GameStatus
    puzzle: List[List[int]]
    user_grid: List[List[Optional[int]]]
    errors_grid: List[List[bool]]
    mistakes: int
    hints_used: int
    max_mistakes: Literal[3] = 3
    max_hints: Literal[3] = 3
    started_at: datetime


class SetCellRequest(BaseModel):
    row: int = Field(..., ge=0, le=8)
    col: int = Field(..., ge=0, le=8)
    value: int = Field(..., ge=0, le=9)


class SetCellResponse(BaseModel):
    user_grid: List[List[Optional[int]]]
    errors_grid: List[List[bool]]
    mistakes: int
    status: GameStatus


class HintResponse(BaseModel):
    row: int
    col: int
    value: int
    hints_used: int
    user_grid: List[List[Optional[int]]]
    errors_grid: List[List[bool]]
    status: GameStatus


class FinishGameRequest(BaseModel):
    elapsed_seconds: int = Field(..., ge=0, le=7 * 24 * 3600)


class FinishGameResponse(BaseModel):
    status: GameStatus
    score: Optional[int]
    mistakes: int
    hints_used: int
    elapsed_seconds: Optional[int]


class LeaderboardEntry(BaseModel):
    rank: int
    user: UserPublic
    weekly_score: int


class MessageResponse(BaseModel):
    detail: str
