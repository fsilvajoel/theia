"""Toques de lembrete na tabela de tarefas.

Acrescenta ``lembrete_toque`` e ``lembrete_em`` a ``tarefas``.

Revision ID: 0010_lembrete_toques
Revises: 0009_dias_sequencias
Create Date: 2026-12-16
"""

from alembic import op

revision = "0010_lembrete_toques"
down_revision = "0009_dias_sequencias"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE tarefas
            ADD COLUMN lembrete_toque SMALLINT
                CONSTRAINT ck_tarefas_lembrete_toque CHECK (lembrete_toque BETWEEN 1 AND 3),
            ADD COLUMN lembrete_em TIMESTAMPTZ;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE tarefas
            DROP COLUMN lembrete_em,
            DROP COLUMN lembrete_toque;
        """
    )
