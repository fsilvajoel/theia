"""Meta do dia: sugestão pelo histórico e escolha da pessoa."""

from dataclasses import dataclass
from datetime import date, timedelta

from tehia.modulos.pontuacao.dominio.meta import DIAS_DE_HISTORICO, ajustar_meta, sugerir_meta
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class SugerirMetaIn:
    usuario_id: UsuarioId
    dia: date
    fator: float = 1.0


class SugerirMetaCasoDeUso:
    def __init__(self, dias: RepositorioDias) -> None:
        self._dias = dias

    async def executar(self, entrada: SugerirMetaIn) -> int:
        historico = await self._dias.pontos_fechados(
            entrada.usuario_id,
            entrada.dia - timedelta(days=DIAS_DE_HISTORICO),
            entrada.dia - timedelta(days=1),
        )
        return sugerir_meta(historico, entrada.fator)


@dataclass(frozen=True, slots=True)
class DefinirMetaIn:
    usuario_id: UsuarioId
    dia: date
    meta: int


class DefinirMetaCasoDeUso:
    def __init__(self, dias: RepositorioDias) -> None:
        self._dias = dias

    async def executar(self, entrada: DefinirMetaIn) -> int | None:
        """Devolve a meta gravada (mínimo 3), ou ``None`` se o dia já fechou."""
        meta = ajustar_meta(entrada.meta)
        gravou = await self._dias.definir_meta(entrada.usuario_id, entrada.dia, meta)
        return meta if gravou else None
