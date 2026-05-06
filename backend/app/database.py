from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings
from app.schemas import LeaderboardEntry

class Base(DeclarativeBase):
    pass


def _create_engine():
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args)


engine = _create_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_leaderbord(db: Session) -> list[LeaderboardEntry]:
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
