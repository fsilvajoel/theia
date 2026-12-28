"""Pendências de apagamento da cópia de mensagens do canal.

Revision ID: 0032_apagamentos_canal
Revises: 0031_web_notices
Create Date: 2026-12-28
"""

from alembic import op

revision = "0032_apagamentos_canal"
down_revision = "0031_web_notices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE apagamentos_canal (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            telefone TEXT NOT NULL,
            solicitado_em TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE apagamentos_canal")
