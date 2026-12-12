"""Adicionar peso das tarefas e livro-razao de pontos.

Revision ID: 0002_pontuacao
Revises: 0001_base
Create Date: 2026-12-11
"""

from alembic import op

revision = "0002_pontuacao"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE tarefas (
            id UUID PRIMARY KEY,
            usuario_id UUID NOT NULL,
            peso SMALLINT,
            status VARCHAR(20) NOT NULL DEFAULT 'ativa',
            concluida_em TIMESTAMPTZ,
            criada_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            CONSTRAINT tarefas_peso_valido CHECK (peso IS NULL OR peso IN (1, 3, 5))
        );
        """
    )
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
        "CREATE INDEX pontos_eventos_usuario_dia_idx "
        "ON pontos_eventos (usuario_id, dia_local);"
    )
    op.execute(
        "CREATE INDEX tarefas_usuario_status_idx "
        "ON tarefas (usuario_id, status);"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS sequencias;")
    op.execute("DROP TABLE IF EXISTS dias;")
    op.execute("DROP TABLE IF EXISTS pontos_eventos;")
    op.execute("DROP TABLE IF EXISTS tarefas;")
