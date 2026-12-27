"""Último sucesso e último erro por modelo de IA (só códigos e horários)."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final, Protocol

import structlog
from sqlalchemy import Engine, text

_log = structlog.get_logger()

INTERVALO_ESCRITA_SEGUNDOS: Final = 30.0


@dataclass(frozen=True, slots=True)
class EstadoModelo:
    modelo: str
    ultimo_sucesso_em: datetime | None
    ultimo_erro_codigo: str | None
    ultimo_erro_em: datetime | None


class ArmazenamentoEstado(Protocol):
    def registrar_sucesso(self, modelo: str, em: datetime) -> None: ...

    def registrar_erro(self, modelo: str, codigo: str, em: datetime) -> None: ...

    def listar(self) -> list[EstadoModelo]: ...


class ArmazenamentoEstadoSql:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def registrar_sucesso(self, modelo: str, em: datetime) -> None:
        with self._engine.begin() as conexao:
            conexao.execute(
                text(
                    "INSERT INTO ia_estado_modelo (modelo, ultimo_sucesso_em) VALUES (:m, :t) "
                    "ON CONFLICT (modelo) DO UPDATE "
                    "SET ultimo_sucesso_em = EXCLUDED.ultimo_sucesso_em"
                ),
                {"m": modelo, "t": em},
            )

    def registrar_erro(self, modelo: str, codigo: str, em: datetime) -> None:
        with self._engine.begin() as conexao:
            conexao.execute(
                text(
                    "INSERT INTO ia_estado_modelo (modelo, ultimo_erro_codigo, ultimo_erro_em) "
                    "VALUES (:m, :c, :t) ON CONFLICT (modelo) DO UPDATE SET "
                    "ultimo_erro_codigo = EXCLUDED.ultimo_erro_codigo, "
                    "ultimo_erro_em = EXCLUDED.ultimo_erro_em"
                ),
                {"m": modelo, "c": codigo, "t": em},
            )

    def listar(self) -> list[EstadoModelo]:
        with self._engine.connect() as conexao:
            linhas = conexao.execute(
                text(
                    "SELECT modelo, ultimo_sucesso_em, ultimo_erro_codigo, ultimo_erro_em "
                    "FROM ia_estado_modelo ORDER BY modelo"
                )
            ).all()
        return [EstadoModelo(str(a), b, c, d) for a, b, c, d in linhas]


class RegistroEstadoModelos:
    """Grava o estado com no máximo uma escrita por modelo e tipo a cada 30 s por processo.

    Um erro com código diferente do último gravado passa direto (é informação nova).
    Falha ao gravar nunca atrapalha a chamada de IA.
    """

    def __init__(
        self,
        armazenamento: ArmazenamentoEstado,
        *,
        intervalo: float = INTERVALO_ESCRITA_SEGUNDOS,
        relogio: Callable[[], float] = time.monotonic,
        agora: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._armazenamento = armazenamento
        self._intervalo = intervalo
        self._relogio = relogio
        self._agora = agora
        self._ultima: dict[tuple[str, str], float] = {}
        self._ultimo_codigo: dict[str, str] = {}

    def sucesso(self, modelo: str) -> None:
        if self._liberado((modelo, "ok")):
            self._gravar(lambda: self._armazenamento.registrar_sucesso(modelo, self._agora()))

    def erro(self, modelo: str, codigo: str) -> None:
        mudou = self._ultimo_codigo.get(modelo) != codigo
        if self._liberado((modelo, "erro"), forcar=mudou):
            self._ultimo_codigo[modelo] = codigo
            self._gravar(lambda: self._armazenamento.registrar_erro(modelo, codigo, self._agora()))

    def _liberado(self, chave: tuple[str, str], *, forcar: bool = False) -> bool:
        agora = self._relogio()
        anterior = self._ultima.get(chave)
        if not forcar and anterior is not None and agora - anterior < self._intervalo:
            return False
        self._ultima[chave] = agora
        return True

    @staticmethod
    def _gravar(acao: Callable[[], None]) -> None:
        try:
            acao()
        except Exception:  # noqa: BLE001 - observabilidade não derruba a IA
            _log.warning("ia.estado_falhou")
