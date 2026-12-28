"""Trilha administrativa (``admin_auditoria``) e tentativas do segundo fator.

As tentativas moram no banco: o limite e o bloqueio de código repetido sobrevivem a
reinício e valem entre processos.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final, Protocol

from sqlalchemy import Engine, text

# Janela e teto de erros. O teto diário limita a força bruta a uma fração mínima dos códigos.
FALHAS_POR_JANELA: Final = 5
JANELA: Final = timedelta(minutes=15)
FALHAS_POR_DIA: Final = 20
_DIA: Final = timedelta(days=1)


class ResultadoMfa(StrEnum):
    OK = "ok"
    INVALIDO = "invalido"
    BLOQUEADO = "bloqueado"


# Recebe o último contador já usado; devolve o contador aceito ou ``None``.
ConferirCodigo = Callable[[int], int | None]


@dataclass(frozen=True, slots=True)
class Alteracao:
    em: datetime
    autor: str
    chave: str
    valor_anterior: str | None
    valor_novo: str | None


class AuditoriaAdmin(Protocol):
    def tentar_mfa(self, autor: str, agora: datetime, conferir: ConferirCodigo) -> ResultadoMfa: ...

    def alteracoes(self, limite: int) -> list[Alteracao]: ...


class AuditoriaAdminSql:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def tentar_mfa(self, autor: str, agora: datetime, conferir: ConferirCodigo) -> ResultadoMfa:
        """Uma tentativa por vez: duas simultâneas não passam juntas pelo teto."""
        with self._engine.begin() as conexao:
            conexao.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('admin.mfa', 0))"))
            recentes, no_dia = conexao.execute(
                text(
                    "SELECT count(*) FILTER (WHERE em > :janela), count(*) "
                    "FROM admin_auditoria WHERE acao = 'mfa.falha' AND em > :dia"
                ),
                {"janela": agora - JANELA, "dia": agora - _DIA},
            ).one()
            if recentes >= FALHAS_POR_JANELA or no_dia >= FALHAS_POR_DIA:
                return ResultadoMfa.BLOQUEADO
            usado = conexao.execute(
                text(
                    "SELECT coalesce(max(contador_totp), 0) FROM admin_auditoria "
                    "WHERE acao = 'mfa.ok'"
                )
            ).scalar_one()
            contador = conferir(int(usado))
            resultado = ResultadoMfa.INVALIDO if contador is None else ResultadoMfa.OK
            conexao.execute(
                text(
                    "INSERT INTO admin_auditoria (em, autor, acao, contador_totp) "
                    "VALUES (:t, :a, :acao, :n)"
                ),
                {
                    "t": agora,
                    "a": autor,
                    "acao": "mfa.falha" if contador is None else "mfa.ok",
                    "n": contador,
                },
            )
        return resultado

    def alteracoes(self, limite: int) -> list[Alteracao]:
        with self._engine.connect() as conexao:
            linhas = conexao.execute(
                text(
                    "SELECT em, autor, chave, valor_anterior, valor_novo FROM admin_auditoria "
                    "WHERE acao = 'config.alterar' ORDER BY id DESC LIMIT :n"
                ),
                {"n": limite},
            ).all()
        return [Alteracao(a, str(b), str(c), d, e) for a, b, c, d, e in linhas]
