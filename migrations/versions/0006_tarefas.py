"""Criar tabela de tarefas capturadas (so a descricao curta extraida).

Revision ID: 0006_tarefas
Revises: 0005_perguntas
Create Date: 2026-12-12
"""

from alembic import op

revision = "0006_tarefas"
down_revision = "0005_perguntas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE tarefas (
            id UUID PRIMARY KEY,
            usuario_id UUID NOT NULL,
            texto TEXT NOT NULL
                CONSTRAINT ck_tarefas_texto CHECK (char_length(texto) BETWEEN 1 AND 120),
            origem TEXT NOT NULL
                CONSTRAINT ck_tarefas_origem CHECK (origem IN ('texto', 'audio', 'encaminhada')),
            status TEXT NOT NULL DEFAULT 'pendente'
                CONSTRAINT ck_tarefas_status CHECK (status IN ('pendente', 'feita', 'descartada')),
            peso SMALLINT NOT NULL
                CONSTRAINT ck_tarefas_peso CHECK (peso IN (1, 3, 5)),
            quando TIMESTAMPTZ,
            criada_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute("CREATE INDEX ix_tarefas_usuario_status ON tarefas (usuario_id, status, criada_em);")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_tarefas_usuario_status;")
    op.execute("DROP TABLE IF EXISTS tarefas;")
