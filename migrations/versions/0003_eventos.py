"""Criar tabela de eventos do motor de conversa.

Revision ID: 0003_eventos
Revises: 0002_motor_conversa
Create Date: 2026-12-12
"""

from alembic import op

revision = "0003_eventos"
down_revision = "0002_motor_conversa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE eventos (
            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            usuario_id UUID,
            tipo TEXT NOT NULL,
            dados JSONB NOT NULL DEFAULT '{}'::jsonb,
            ocorrido_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        "CREATE INDEX ix_eventos_usuario_id_ocorrido_em ON eventos (usuario_id, ocorrido_em);"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_eventos_usuario_id_ocorrido_em;")
    op.execute("DROP TABLE IF EXISTS eventos;")
