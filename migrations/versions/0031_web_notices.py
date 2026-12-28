"""Avisos no WhatsApp das tarefas da web: opt-in e marcas de envio.

Revision ID: 0031_web_notices
Revises: 0030_cobrancas
"""

import sqlalchemy as sa
from alembic import op

revision = "0031_web_notices"
down_revision = "0030_cobrancas"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("usuarios", "aviso_web_desde"),
    ("tarefas", "aviso_criacao_em"),
    ("tarefas", "aviso_hora_em"),
)
_INDEX = "ix_tarefas_avisos_web"


def upgrade() -> None:
    for table, column in _COLUMNS:
        op.add_column(table, sa.Column(column, sa.DateTime(timezone=True), nullable=True))
    # A varredura roda a cada minuto e só olha tarefas pendentes da web.
    op.create_index(
        _INDEX,
        "tarefas",
        ["usuario_id"],
        postgresql_where=sa.text("origem = 'web' AND status = 'pendente'"),
    )


def downgrade() -> None:
    op.drop_index(_INDEX, table_name="tarefas")
    for table, column in reversed(_COLUMNS):
        op.drop_column(table, column)
