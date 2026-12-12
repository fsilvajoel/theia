"""Criar tabela de perguntas com opcoes enviadas ao usuario.

Revision ID: 0005_perguntas
Revises: 0004_usuarios
Create Date: 2026-12-12
"""

from alembic import op

revision = "0005_perguntas"
down_revision = "0004_usuarios"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE perguntas (
            id UUID PRIMARY KEY,
            usuario_id UUID NOT NULL,
            fluxo TEXT NOT NULL,
            id_mensagem_canal TEXT,
            opcoes JSONB NOT NULL
                CONSTRAINT ck_perguntas_opcoes
                CHECK (jsonb_typeof(opcoes) = 'array'
                       AND jsonb_array_length(opcoes) BETWEEN 2 AND 4),
            criada_em TIMESTAMPTZ NOT NULL,
            expira_em TIMESTAMPTZ NOT NULL,
            respondida_em TIMESTAMPTZ
        );
        """
    )
    op.execute(
        "CREATE INDEX ix_perguntas_usuario_criada_em ON perguntas (usuario_id, criada_em DESC);"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_perguntas_usuario_criada_em;")
    op.execute("DROP TABLE IF EXISTS perguntas;")
