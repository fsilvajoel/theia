from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Index, SmallInteger, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UndoRecordModel(Base):
    """Espelho da tabela ``acoes_desfazer`` (migração 0038): só ids e horários."""

    __tablename__ = "acoes_desfazer"

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    entradas: Mapped[list[dict[str, str | int | None]]] = mapped_column(JSONB, nullable=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TarefaModelo(Base):
    """Espelho da tabela ``tarefas`` das migrações 0006, 0007, 0010, 0011 e 0012."""

    __tablename__ = "tarefas"
    __table_args__ = (
        CheckConstraint("char_length(texto) BETWEEN 1 AND 120", name="ck_tarefas_texto"),
        CheckConstraint(
            "origem IN ('texto', 'audio', 'encaminhada', 'web')", name="ck_tarefas_origem"
        ),
        CheckConstraint("status IN ('pendente', 'feita', 'descartada')", name="ck_tarefas_status"),
        CheckConstraint("peso IN (1, 3, 5)", name="ck_tarefas_peso"),
        CheckConstraint("lembrete_toque BETWEEN 1 AND 3", name="ck_tarefas_lembrete_toque"),
        Index("ix_tarefas_usuario_status", "usuario_id", "status", "criada_em"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    origem: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pendente")
    peso: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    quando: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    concluida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lembrete_toque: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    lembrete_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lembrete_respondido_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    lembrete_recuperacao_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    aviso_criacao_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    aviso_hora_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
