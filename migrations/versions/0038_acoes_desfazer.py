"""Diário do "desfaz": o que a última mensagem mudou (só ids e horários).

Revision ID: 0038_acoes_desfazer
Revises: 0039_meta_diaria
Create Date: 2026-12-28
"""

from alembic import op

revision = "0038_acoes_desfazer"
down_revision = "0039_meta_diaria"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE acoes_desfazer (
            usuario_id UUID PRIMARY KEY,
            entradas JSONB NOT NULL,
            criada_em TIMESTAMPTZ NOT NULL,
            expira_em TIMESTAMPTZ NOT NULL
        )
        """
    )
    op.execute("ALTER TABLE acoes_desfazer ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("DROP TABLE acoes_desfazer")
