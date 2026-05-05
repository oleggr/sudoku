from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Game, GameStatus, User
from app.schemas import LeaderboardEntry, UserPublic

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("", response_model=list[LeaderboardEntry])
def weekly_top(db: Annotated[Session, Depends(get_db)]) -> list[LeaderboardEntry]:
    since = datetime.utcnow() - timedelta(days=7)
    stmt = (
        select(User.id, User.username, func.coalesce(func.sum(Game.score), 0).label("weekly_score"))
        .join(Game, Game.user_id == User.id)
        .where(Game.status == GameStatus.won, Game.completed_at.isnot(None), Game.completed_at >= since)
        .group_by(User.id, User.username)
        .order_by(func.sum(Game.score).desc())
        .limit(5)
    )
    rows = db.execute(stmt).all()
    out: list[LeaderboardEntry] = []
    for i, row in enumerate(rows, start=1):
        out.append(
            LeaderboardEntry(
                rank=i,
                user=UserPublic(id=row.id, username=row.username),
                weekly_score=int(row.weekly_score),
            )
        )
    return out
