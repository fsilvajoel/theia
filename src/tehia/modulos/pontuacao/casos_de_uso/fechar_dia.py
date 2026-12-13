"""Fecha o dia local de uma pessoa. Idempotente e sem commit."""

from dataclasses import dataclass
from datetime import date

from tehia.modulos.pontuacao.casos_de_uso.meta import SugerirMetaCasoDeUso, SugerirMetaIn
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import (
    PESO_MINIMO_RESGATE,
    fechar_dia,
    resgatar,
)
from tehia.modulos.pontuacao.providers.fechamento import (
    ConsultaTarefasPesadas,
    RepositorioDias,
    RepositorioSequencias,
)
from tehia.modulos.pontuacao.providers.progresso import ConsultaProgresso
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort


@dataclass(frozen=True, slots=True)
class FecharDiaIn:
    usuario_id: UsuarioId
    dia: date


class FecharDiaCasoDeUso:
    def __init__(
        self,
        dias: RepositorioDias,
        sequencias: RepositorioSequencias,
        progresso: ConsultaProgresso,
        pesadas: ConsultaTarefasPesadas,
        relogio: RelogioPort,
    ) -> None:
        self._dias = dias
        self._sequencias = sequencias
        self._progresso = progresso
        self._pesadas = pesadas
        self._relogio = relogio
        self._sugerir = SugerirMetaCasoDeUso(dias)

    async def executar(self, entrada: FecharDiaIn) -> Dia:
        usuario, dia = entrada.usuario_id, entrada.dia
        # A trava da sequência vem antes da leitura do dia: execuções concorrentes fazem fila.
        estado = await self._sequencias.travar(usuario)
        existente = await self._dias.por_dia(usuario, dia)
        if existente is not None and existente.fechado_em is not None:
            return existente
        meta = (
            existente.meta
            if existente is not None
            else await self._sugerir.executar(SugerirMetaIn(usuario, dia))
        )
        progresso = await self._progresso.progresso_do_dia(usuario, dia.isoformat())
        if await self._pesadas.concluiu_com_peso(usuario, dia, PESO_MINIMO_RESGATE):
            estado = resgatar(estado, dia) or estado
        fechamento = fechar_dia(estado, dia, progresso.pontos >= meta)
        fechado = Dia(
            usuario_id=usuario,
            dia=dia,
            meta=meta,
            pontos=progresso.pontos,
            situacao=fechamento.situacao,
            fechado_em=self._relogio.agora(),
        )
        await self._sequencias.salvar(usuario, fechamento.estado)
        await self._dias.fechar(fechado)
        return fechado
