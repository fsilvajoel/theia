"""Armazenamento da configuração operacional (tabela ``configuracao_operacional``)."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import Engine, text


@dataclass(frozen=True, slots=True)
class ValorConfiguracao:
    """Valor guardado e quando foi atualizado."""

    valor: str
    atualizado_em: datetime


class ArmazenamentoConfiguracao(Protocol):
    def ler(self, chave: str) -> ValorConfiguracao | None: ...

    def gravar(self, chave: str, valor: str) -> ValorConfiguracao: ...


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

    def gravar(self, chave: str, valor: str) -> ValorConfiguracao:
        agora = datetime.now(UTC)
        with self._engine.begin() as conexao:
            conexao.execute(
                text(
                    "INSERT INTO configuracao_operacional (chave, valor, atualizado_em) "
                    "VALUES (:c, :v, :t) ON CONFLICT (chave) DO UPDATE "
                    "SET valor = EXCLUDED.valor, atualizado_em = EXCLUDED.atualizado_em"
                ),
                {"c": chave, "v": valor, "t": agora},
            )
        return ValorConfiguracao(valor, agora)
