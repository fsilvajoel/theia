"""Coluna lembrete_respondido_em em tarefas.

Registra quando o usuário respondeu ao último toque do lembrete.
Permite contar ocorrências consecutivas sem resposta para aplicar o teto de ritmo.

Revision ID: 0011_lembrete_respondido
Revises: 0010_lembrete_toques
Create Date: 2026-12-17
"""

from alembic import op

revision = "0011_lembrete_respondido"
down_revision = "0010_lembrete_toques"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE tarefas
            ADD COLUMN lembrete_respondido_em TIMESTAMPTZ;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE tarefas
            DROP COLUMN lembrete_respondido_em;
        """
    )
