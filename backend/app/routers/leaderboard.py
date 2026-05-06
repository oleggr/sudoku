from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_leaderbord
from app.models import Game, GameStatus, User
from app.schemas import LeaderboardEntry, UserPublic

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("", response_model=list[LeaderboardEntry])
def weekly_top(db: Annotated[Session, Depends(get_db)]) -> list[LeaderboardEntry]:
    since = datetime.utcnow() - timedelta(days=7)
    leaderboard = get_leaderbord(db)
    return leaderboard
