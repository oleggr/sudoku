from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Game, GameStatus, User
from app.schemas import LoginRequest, UserMe, UserPublic

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=UserPublic)
def login(payload: LoginRequest, request: Request, db: Annotated[Session, Depends(get_db)]) -> User:
    name = payload.username
    user = db.query(User).filter(User.username == name).first()
    if user is None:
        user = User(username=name)
        db.add(user)
        db.commit()
        db.refresh(user)
    request.session["user_id"] = user.id
    return user


@router.post("/logout")
def logout(request: Request) -> dict[str, str]:
    request.session.clear()
    return {"detail": "Вы вышли"}


@router.get("/me", response_model=UserMe)
def me(request: Request, db: Annotated[Session, Depends(get_db)]) -> UserMe:
    uid = request.session.get("user_id")
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется вход")
    user = db.query(User).filter(User.id == int(uid)).first()
    if user is None:
        request.session.clear()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Сессия недействительна")

    total_stmt = select(func.coalesce(func.sum(Game.score), 0)).where(
        Game.user_id == user.id,
        Game.status == GameStatus.won,
        Game.score.isnot(None),
    )
    total_score = int(db.execute(total_stmt).scalar_one())

    since = datetime.utcnow() - timedelta(days=7)
    week_stmt = select(func.coalesce(func.sum(Game.score), 0)).where(
        Game.user_id == user.id,
        Game.status == GameStatus.won,
        Game.score.isnot(None),
        Game.completed_at.isnot(None),
        Game.completed_at >= since,
    )
    weekly_score = int(db.execute(week_stmt).scalar_one())

    return UserMe(
        id=user.id,
        username=user.username,
        total_score=total_score,
        weekly_score=weekly_score,
    )
