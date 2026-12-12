"""Criar tabelas do motor de conversa: estado_conversa e acoes_executadas.

Revision ID: 0002_motor_conversa
Revises: 0003_mensagens_pendentes
Create Date: 2026-12-11
"""

from alembic import op

revision = "0002_motor_conversa"
down_revision = "0003_mensagens_pendentes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE estado_conversa (
            usuario_id UUID PRIMARY KEY,
            fluxo TEXT NOT NULL,
            passo TEXT NOT NULL,
            dados JSONB NOT NULL DEFAULT '{}'::jsonb,
            atualizado_em TIMESTAMPTZ NOT NULL,
            expira_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute("CREATE INDEX ix_estado_conversa_expira_em ON estado_conversa (expira_em);")
    op.execute(
        """
        CREATE TABLE acoes_executadas (
            chave TEXT PRIMARY KEY,
            executada_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS acoes_executadas;")
    op.execute("DROP INDEX IF EXISTS ix_estado_conversa_expira_em;")
    op.execute("DROP TABLE IF EXISTS estado_conversa;")
