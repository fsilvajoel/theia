"""Coluna lembrete_recuperacao_em em tarefas.

Vaga reservada para enviar um toque atrasado, usada para espaçar as recuperações de uma pessoa.

Revision ID: 0012_lembrete_recuperacao
Revises: 0011_lembrete_respondido
Create Date: 2026-12-17
"""

from alembic import op

revision = "0012_lembrete_recuperacao"
down_revision = "0011_lembrete_respondido"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE tarefas ADD COLUMN lembrete_recuperacao_em TIMESTAMPTZ;")


def downgrade() -> None:
    op.execute("ALTER TABLE tarefas DROP COLUMN lembrete_recuperacao_em;")
