"""Configuração operacional em tabela e estado por modelo de IA. Só acrescenta.

Revision ID: 0023_roteamento_ia
Revises: 0022_cards_dia21
Create Date: 2026-12-27
"""

from alembic import op

revision = "0023_roteamento_ia"
down_revision = "0022_cards_dia21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE configuracao_operacional (
            chave TEXT PRIMARY KEY,
            valor TEXT NOT NULL,
            atualizado_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE ia_estado_modelo (
            modelo TEXT PRIMARY KEY,
            ultimo_sucesso_em TIMESTAMPTZ,
            ultimo_erro_codigo TEXT,
            ultimo_erro_em TIMESTAMPTZ
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE ia_estado_modelo;")
    op.execute("DROP TABLE configuracao_operacional;")
