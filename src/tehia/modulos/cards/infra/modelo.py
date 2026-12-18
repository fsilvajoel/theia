from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, PrimaryKeyConstraint, SmallInteger
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class CardModel(Base):
    """Espelho da tabela ``cards`` da migração 0022 (PK composta)."""

    __tablename__ = "cards"
    __table_args__ = (PrimaryKeyConstraint("user_id", "challenge_day", name="cards_pkey"),)

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    challenge_day: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    tasks_done: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    days_on_goal: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    best_streak: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
