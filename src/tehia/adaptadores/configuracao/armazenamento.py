"""Armazenamento da configuração operacional (tabela ``configuracao_operacional``).

Toda gravação deixa uma linha em ``admin_auditoria`` na mesma transação: quem, chave,
valor anterior, valor novo e quando. Só entram aqui parâmetros operacionais, nunca segredo.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import Connection, Engine, text

AUTOR_SISTEMA = "sistema"


@dataclass(frozen=True, slots=True)
class ValorConfiguracao:
    """Valor guardado e quando foi atualizado."""

    valor: str
    atualizado_em: datetime


class ArmazenamentoConfiguracao(Protocol):
    def ler(self, chave: str) -> ValorConfiguracao | None: ...

    def gravar(self, chave: str, valor: str, *, autor: str = ...) -> ValorConfiguracao: ...


class ArmazenamentoEditavel(ArmazenamentoConfiguracao, Protocol):
    """Também volta ao padrão (apaga o valor do banco)."""

    def remover(self, chave: str, *, autor: str) -> None: ...


def _travar_e_ler(conexao: Connection, chave: str) -> str | None:
    """Valor atual, com a chave travada até o commit: o "anterior" da auditoria não mente."""
    conexao.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:t, 0))"), {"t": f"config:{chave}"}
    )
    linha = conexao.execute(
        text("SELECT valor FROM configuracao_operacional WHERE chave = :c"), {"c": chave}
    ).one_or_none()
    return None if linha is None else str(linha[0])


def _auditar(
    conexao: Connection,
    *,
    autor: str,
    chave: str,
    anterior: str | None,
    novo: str | None,
    em: datetime,
) -> None:
    conexao.execute(
        text(
            "INSERT INTO admin_auditoria (em, autor, acao, chave, valor_anterior, valor_novo) "
            "VALUES (:t, :a, 'config.alterar', :c, :v0, :v1)"
        ),
        {"t": em, "a": autor, "c": chave, "v0": anterior, "v1": novo},
    )


class ArmazenamentoSql:
    """Implementação síncrona sobre Postgres (a IA roda em threads síncronas)."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def ler(self, chave: str) -> ValorConfiguracao | None:
        with self._engine.connect() as conexao:
            linha = conexao.execute(
                text("SELECT valor, atualizado_em FROM configuracao_operacional WHERE chave = :c"),
                {"c": chave},
            ).one_or_none()
        if linha is None:
            return None
        return ValorConfiguracao(str(linha[0]), linha[1])

    def gravar(self, chave: str, valor: str, *, autor: str = AUTOR_SISTEMA) -> ValorConfiguracao:
        agora = datetime.now(UTC)
        with self._engine.begin() as conexao:
            anterior = _travar_e_ler(conexao, chave)
            conexao.execute(
                text(
                    "INSERT INTO configuracao_operacional (chave, valor, atualizado_em) "
                    "VALUES (:c, :v, :t) ON CONFLICT (chave) DO UPDATE "
                    "SET valor = EXCLUDED.valor, atualizado_em = EXCLUDED.atualizado_em"
                ),
                {"c": chave, "v": valor, "t": agora},
            )
            _auditar(conexao, autor=autor, chave=chave, anterior=anterior, novo=valor, em=agora)
        return ValorConfiguracao(valor, agora)

    def remover(self, chave: str, *, autor: str) -> None:
        with self._engine.begin() as conexao:
            anterior = _travar_e_ler(conexao, chave)
            if anterior is None:
                return
            conexao.execute(
                text("DELETE FROM configuracao_operacional WHERE chave = :c"), {"c": chave}
            )
            _auditar(
                conexao,
                autor=autor,
                chave=chave,
                anterior=anterior,
                novo=None,
                em=datetime.now(UTC),
            )
