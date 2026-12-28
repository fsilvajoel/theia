"""Salas de 25 minutos: sessão, presença e aviso de sessão. Sem texto livre.

Revision ID: 0027_salas
Revises: 0026_desafios
Create Date: 2026-12-28
"""

from alembic import op

revision = "0027_salas"
down_revision = "0026_desafios"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ``vigente`` é desligada ao abrir a sessão seguinte; o índice parcial garante que só
    # uma por desafio esteja ligada, mesmo com dois toques ao mesmo tempo.
    op.execute(
        """
        CREATE TABLE salas_sessoes (
            id UUID PRIMARY KEY,
            desafio_id UUID NOT NULL REFERENCES desafios (id) ON DELETE CASCADE,
            inicio TIMESTAMPTZ NOT NULL,
            fim TIMESTAMPTZ NOT NULL,
            vigente BOOLEAN NOT NULL DEFAULT TRUE,
            UNIQUE (id, desafio_id),
            CHECK (fim = inicio + INTERVAL '25 minutes')
        );
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX salas_sessoes_vigente_idx ON salas_sessoes (desafio_id) WHERE vigente;"
    )
    # Sair do desafio (ou apagar a conta) leva a presença junto, pela cascata.
    op.execute(
        """
        CREATE TABLE salas_presencas (
            sessao_id UUID NOT NULL,
            desafio_id UUID NOT NULL,
            usuario_id UUID NOT NULL,
            modo TEXT NOT NULL CHECK (modo IN ('neutro', 'assunto')),
            entrou_em TIMESTAMPTZ NOT NULL,
            resposta TEXT CHECK (resposta IN ('fiz', 'avancei', 'travei')),
            respondida_em TIMESTAMPTZ,
            PRIMARY KEY (sessao_id, usuario_id),
            CHECK ((resposta IS NULL) = (respondida_em IS NULL)),
            FOREIGN KEY (sessao_id, desafio_id)
                REFERENCES salas_sessoes (id, desafio_id) ON DELETE CASCADE,
            FOREIGN KEY (desafio_id, usuario_id) REFERENCES participacoes ON DELETE CASCADE
        );
        """
    )
    op.execute(
        "CREATE INDEX salas_presencas_pessoa_idx ON salas_presencas (desafio_id, usuario_id);"
    )
    # Linha presente: aviso ligado. Sem linha (o padrão): desligado.
    op.execute(
        """
        CREATE TABLE salas_avisos_ligados (
            usuario_id UUID PRIMARY KEY REFERENCES usuarios (id) ON DELETE CASCADE,
            ligado_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    # A chave garante no máximo um aviso por dia (dia no fuso da pessoa).
    op.execute(
        """
        CREATE TABLE salas_avisos_enviados (
            usuario_id UUID NOT NULL REFERENCES usuarios (id) ON DELETE CASCADE,
            dia DATE NOT NULL,
            enviado_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (usuario_id, dia)
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS salas_avisos_enviados;")
    op.execute("DROP TABLE IF EXISTS salas_avisos_ligados;")
    op.execute("DROP TABLE IF EXISTS salas_presencas;")
    op.execute("DROP TABLE IF EXISTS salas_sessoes;")
