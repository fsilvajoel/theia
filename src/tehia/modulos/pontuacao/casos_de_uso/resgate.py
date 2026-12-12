"""Resgate imediato: a conclusão de uma tarefa de peso 3+ recupera a sequência de ontem."""

from dataclasses import replace
from datetime import date

from tehia.modulos.pontuacao.dominio.sequencia import PESO_MINIMO_RESGATE, resgatar
from tehia.modulos.pontuacao.providers.fechamento import RepositorioSequencias
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pontos import LancamentoPontos, LivroPontosPort, SaldoDia


class LivroPontosComResgate(LivroPontosPort):
    """Envolve o livro-razão; a composição usa este no lugar do livro simples."""

    def __init__(self, livro: LivroPontosPort, sequencias: RepositorioSequencias) -> None:
        self._livro = livro
        self._sequencias = sequencias

    async def lancar(self, lancamento: LancamentoPontos) -> SaldoDia:
        saldo = await self._livro.lancar(lancamento)
        if not saldo.lancamento_novo or int(lancamento.pontos) < PESO_MINIMO_RESGATE:
            return saldo
        estado = await self._sequencias.travar(lancamento.usuario_id)
        restaurado = resgatar(estado, date.fromisoformat(lancamento.dia_local))
        if restaurado is None:
            return saldo
        await self._sequencias.salvar(lancamento.usuario_id, restaurado)
        return replace(saldo, sequencia_restaurada=True)

    async def saldo(self, usuario_id: UsuarioId, dia_local: str) -> SaldoDia:
        return await self._livro.saldo(usuario_id, dia_local)
