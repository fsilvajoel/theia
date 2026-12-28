"""Cobranças: devolução pedida e desafio liberado por este pagamento.

Revision ID: 0032_cobrancas_acompanhamento
Revises: 0031_web_notices
"""

from alembic import op

revision = "0032_cobrancas_acompanhamento"
down_revision = "0031_web_notices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE cobrancas "
        "ADD COLUMN estorno_pedido_em TIMESTAMPTZ NULL, "
        "ADD COLUMN liberou_desafio BOOLEAN NOT NULL DEFAULT false;"
    )
    op.execute("UPDATE cobrancas SET liberou_desafio = true WHERE situacao = 'paga';")


def downgrade() -> None:
    op.execute("ALTER TABLE cobrancas DROP COLUMN estorno_pedido_em, DROP COLUMN liberou_desafio;")
