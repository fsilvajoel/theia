"""Horário do resumo do fim do dia, pergunta única e um envio por dia.

Revision ID: 0043_resumo_horario
Revises: 0042_versao_termo
"""

from alembic import op

revision = "0043_resumo_horario"
down_revision = "0042_versao_termo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE usuarios ADD COLUMN resumo_horario TIME NULL, "
        "ADD COLUMN resumo_perguntado_em TIMESTAMPTZ NULL, "
        "ADD COLUMN resumo_ultimo_dia DATE NULL"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE usuarios DROP COLUMN resumo_horario, "
        "DROP COLUMN resumo_perguntado_em, DROP COLUMN resumo_ultimo_dia"
    )
