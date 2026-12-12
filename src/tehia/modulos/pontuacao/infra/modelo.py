from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class PontoEventoModelo(Base):
    """Espelho da tabela ``pontos_eventos`` da migração 0007."""

    __tablename__ = "pontos_eventos"
    __table_args__ = (
        CheckConstraint("pontos IN (1, 3, 5)", name="pontos_eventos_pontos_validos"),
        UniqueConstraint("tarefa_id", name="pontos_eventos_tarefa_unica"),
        Index("pontos_eventos_usuario_dia_idx", "usuario_id", "dia_local"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    tarefa_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    mensagem_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pontos: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    dia_local: Mapped[str] = mapped_column(String(10), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
