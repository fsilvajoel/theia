"""Área administrativa: trilha de alterações e de tentativas do segundo fator.

Revision ID: 0034_admin_audit
Revises: 0032_cobrancas_acompanhamento
"""

import sqlalchemy as sa
from alembic import op

revision = "0034_admin_audit"
down_revision = "0032_cobrancas_acompanhamento"
branch_labels = None
depends_on = None

_TABLE = "admin_auditoria"


def upgrade() -> None:
    op.create_table(
        _TABLE,
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("autor", sa.Text, nullable=False),
        sa.Column("acao", sa.Text, nullable=False),
        sa.Column("chave", sa.Text, nullable=True),
        sa.Column("valor_anterior", sa.Text, nullable=True),
        sa.Column("valor_novo", sa.Text, nullable=True),
        sa.Column("contador_totp", sa.BigInteger, nullable=True),
    )
    op.create_index("ix_admin_auditoria_acao_em", _TABLE, ["acao", "em"])


def downgrade() -> None:
    op.drop_index("ix_admin_auditoria_acao_em", table_name=_TABLE)
    op.drop_table(_TABLE)
