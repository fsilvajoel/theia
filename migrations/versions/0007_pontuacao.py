"""Adicionar livro-razao de pontos, dias e sequencias; marca a conclusao das tarefas.

A tabela ``tarefas`` (com ``peso`` 1/3/5) ja vem da 0006_tarefas; aqui so entra
``concluida_em``.

Revision ID: 0007_pontuacao
Revises: 0006_tarefas
Create Date: 2026-12-11
"""

from alembic import op

revision = "0007_pontuacao"
down_revision = "0006_tarefas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE tarefas ADD COLUMN concluida_em TIMESTAMPTZ;")
    op.execute(
        """
        CREATE TABLE pontos_eventos (
            id UUID PRIMARY KEY,
            usuario_id UUID NOT NULL,
            tarefa_id UUID NOT NULL,
            mensagem_id VARCHAR(255),
            pontos SMALLINT NOT NULL,
            dia_local VARCHAR(10) NOT NULL,
            criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            CONSTRAINT pontos_eventos_pontos_validos CHECK (pontos IN (1, 3, 5)),
            CONSTRAINT pontos_eventos_tarefa_unica UNIQUE (tarefa_id)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE dias (
            usuario_id UUID NOT NULL,
            dia_local VARCHAR(10) NOT NULL,
            meta SMALLINT NOT NULL DEFAULT 10,
            bateria VARCHAR(10),
            pontos SMALLINT NOT NULL DEFAULT 0,
            na_meta BOOLEAN NOT NULL DEFAULT FALSE,
            PRIMARY KEY (usuario_id, dia_local),
            CONSTRAINT dias_meta_minima CHECK (meta >= 3),
            CONSTRAINT dias_bateria_valida CHECK (
                bateria IS NULL OR bateria IN ('baixa', 'media', 'cheia')
            )
        );
        """
    )
    op.execute(
        """
        CREATE TABLE sequencias (
            usuario_id UUID PRIMARY KEY,
            atual SMALLINT NOT NULL DEFAULT 0,
            maior SMALLINT NOT NULL DEFAULT 0,
            coringa_usado_semana VARCHAR(10),
            resgate_usado_em VARCHAR(10)
        );
        """
    )
    op.execute(
        "CREATE INDEX pontos_eventos_usuario_dia_idx ON pontos_eventos (usuario_id, dia_local);"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS sequencias;")
    op.execute("DROP TABLE IF EXISTS dias;")
    op.execute("DROP TABLE IF EXISTS pontos_eventos;")
    op.execute("ALTER TABLE tarefas DROP COLUMN IF EXISTS concluida_em;")
