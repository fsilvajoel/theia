"""Cobranças Pix do desafio pago e avisos do provedor. Nenhum dado do pagador.

Revision ID: 0030_cobrancas
Revises: 0028_whatsapp_link
Create Date: 2026-12-28
"""

from alembic import op

revision = "0030_cobrancas"
# PENDENTE: quem integra troca para "0029_cartao_desafio".
down_revision = "0028_whatsapp_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE cobrancas (
            id UUID PRIMARY KEY,
            desafio_id UUID REFERENCES desafios (id) ON DELETE SET NULL,
            usuario_id UUID,
            provedor TEXT NOT NULL,
            id_externo TEXT UNIQUE,
            valor_centavos INTEGER NOT NULL CHECK (valor_centavos > 0),
            situacao TEXT NOT NULL CHECK (situacao IN
                ('criada','paga','vencida','divergente','a_devolver','estornada')),
            expira_em TIMESTAMPTZ NOT NULL,
            criada_em TIMESTAMPTZ NOT NULL,
            paga_em TIMESTAMPTZ,
            estornada_em TIMESTAMPTZ
        );
        """
    )
    # No máximo uma cobrança aberta por desafio.
    op.execute(
        "CREATE UNIQUE INDEX cobrancas_aberta_idx ON cobrancas (desafio_id) "
        "WHERE situacao = 'criada';"
    )
    op.execute("CREATE INDEX cobrancas_desafio_idx ON cobrancas (desafio_id);")
    op.execute("CREATE INDEX cobrancas_usuario_idx ON cobrancas (usuario_id);")
    op.execute(
        """
        CREATE TABLE avisos_pagamento (
            provedor TEXT NOT NULL,
            id_evento TEXT NOT NULL,
            cobranca_id UUID NOT NULL REFERENCES cobrancas (id) ON DELETE CASCADE,
            recebido_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (provedor, id_evento)
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS avisos_pagamento;")
    op.execute("DROP TABLE IF EXISTS cobrancas;")
