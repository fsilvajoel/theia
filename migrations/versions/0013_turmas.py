"""Criar turmas do desafio, inscrições e fila de espera; insere a turma 1.

Revision ID: 0013_turmas
Revises: 0012_lembrete_recuperacao
Create Date: 2026-12-17
"""

from alembic import op

revision = "0013_turmas"
down_revision = "0012_lembrete_recuperacao"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE turmas (
            id SMALLINT PRIMARY KEY,
            inicio DATE NOT NULL,
            vagas SMALLINT NOT NULL CONSTRAINT turmas_vagas_positivas CHECK (vagas > 0),
            limite_onboarding_dia SMALLINT NOT NULL
                CONSTRAINT turmas_limite_positivo CHECK (limite_onboarding_dia > 0)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE inscricoes_turma (
            turma_id SMALLINT NOT NULL REFERENCES turmas (id),
            usuario_id UUID NOT NULL,
            inscrito_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (turma_id, usuario_id)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE fila_espera (
            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            turma_id SMALLINT NOT NULL REFERENCES turmas (id),
            usuario_id UUID NOT NULL,
            entrou_em TIMESTAMPTZ NOT NULL,
            CONSTRAINT fila_espera_turma_usuario_unica UNIQUE (turma_id, usuario_id)
        );
        """
    )
    op.execute(
        """
        INSERT INTO turmas (id, inicio, vagas, limite_onboarding_dia)
        VALUES (1, DATE '2027-01-02', 150, 30);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS fila_espera;")
    op.execute("DROP TABLE IF EXISTS inscricoes_turma;")
    op.execute("DROP TABLE IF EXISTS turmas;")
