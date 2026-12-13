from dataclasses import dataclass

from tehia.modulos.pontuacao.providers.progresso import ConsultaProgresso, ProgressoDia
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.tempo import dia_local


@dataclass(frozen=True, slots=True)
class ConsultarProgressoIn:
    usuario_id: UsuarioId
    fuso: str


class ConsultarProgressoCasoDeUso:
    """Progresso de hoje (no fuso da pessoa), lido só do livro-razão."""

    def __init__(self, consulta: ConsultaProgresso, relogio: RelogioPort) -> None:
        self._consulta = consulta
        self._relogio = relogio

    async def executar(self, entrada: ConsultarProgressoIn) -> ProgressoDia:
        hoje = dia_local(self._relogio.agora(), entrada.fuso)
        return await self._consulta.progresso_do_dia(entrada.usuario_id, hoje)
