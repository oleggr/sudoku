from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    FinishGameRequest,
    FinishGameResponse,
    GameStateResponse,
    HintResponse,
    SetCellRequest,
    SetCellResponse,
    StartGameRequest,
)
from app.services import game_service

router = APIRouter(prefix="/api/games", tags=["games"])


@router.post("", response_model=GameStateResponse)
def start_game(
    payload: StartGameRequest,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> GameStateResponse:
    game = game_service.start_game(db, user, payload.difficulty)
    st = game_service.game_to_state(game)
    return GameStateResponse(**st)


@router.get("/{game_id}", response_model=GameStateResponse)
def get_game(
    game_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> GameStateResponse:
    try:
        game = game_service.get_game_or_404(db, game_id, user.id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Игра не найдена")
    return GameStateResponse(**game_service.game_to_state(game))


@router.post("/{game_id}/cell", response_model=SetCellResponse)
def set_cell(
    game_id: int,
    payload: SetCellRequest,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> SetCellResponse:
    try:
        game = game_service.get_game_or_404(db, game_id, user.id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Игра не найдена")
    try:
        game = game_service.set_cell(db, game, payload.row, payload.col, payload.value)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    st = game_service.game_to_state(game)
    return SetCellResponse(
        user_grid=st["user_grid"],
        errors_grid=st["errors_grid"],
        mistakes=st["mistakes"],
        status=st["status"],
    )


@router.post("/{game_id}/hint", response_model=HintResponse)
def hint(
    game_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> HintResponse:
    try:
        game = game_service.get_game_or_404(db, game_id, user.id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Игра не найдена")
    try:
        r, c, v = game_service.apply_hint(db, game)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    st = game_service.game_to_state(game)
    return HintResponse(
        row=r,
        col=c,
        value=v,
        hints_used=st["hints_used"],
        user_grid=st["user_grid"],
        errors_grid=st["errors_grid"],
        status=st["status"],
    )


@router.post("/{game_id}/finish", response_model=FinishGameResponse)
def finish(
    game_id: int,
    payload: FinishGameRequest,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> FinishGameResponse:
    try:
        game = game_service.get_game_or_404(db, game_id, user.id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Игра не найдена")
    try:
        game = game_service.finish_game(db, game, payload.elapsed_seconds)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return FinishGameResponse(
        status=game.status,
        score=game.score,
        mistakes=game.mistakes,
        hints_used=game.hints_used,
        elapsed_seconds=game.elapsed_seconds,
    )
