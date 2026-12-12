from datetime import datetime

from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.shared.conversa.estado import TTL_ESTADO, DadosEstado, EstadoConversa
from tehia.shared.ids import UsuarioId


class FakeRepositorioEstado(RepositorioEstado):
    """Repositório do estado da conversa em memória, para testes."""

    def __init__(self) -> None:
        self._estados: dict[UsuarioId, EstadoConversa] = {}

    async def obter(self, usuario_id: UsuarioId, agora: datetime) -> EstadoConversa | None:
        estado = self._estados.get(usuario_id)
        if estado is None or estado.expirado(agora):
            return None
        return self._copia(estado)

    async def salvar(
        self,
        usuario_id: UsuarioId,
        fluxo: str,
        passo: str,
        dados: DadosEstado,
        agora: datetime,
    ) -> EstadoConversa:
        estado = EstadoConversa(
            usuario_id=usuario_id,
            fluxo=fluxo,
            passo=passo,
            dados=dict(dados),
            atualizado_em=agora,
            expira_em=agora + TTL_ESTADO,
        )
        self._estados[usuario_id] = estado
        return self._copia(estado)

    async def limpar(self, usuario_id: UsuarioId) -> None:
        self._estados.pop(usuario_id, None)

    async def remover_expirados(self, agora: datetime) -> int:
        expirados = [
            usuario_id for usuario_id, estado in self._estados.items() if estado.expirado(agora)
        ]
        for usuario_id in expirados:
            del self._estados[usuario_id]
        return len(expirados)

    @staticmethod
    def _copia(estado: EstadoConversa) -> EstadoConversa:
        return EstadoConversa(
            usuario_id=estado.usuario_id,
            fluxo=estado.fluxo,
            passo=estado.passo,
            dados=dict(estado.dados),
            atualizado_em=estado.atualizado_em,
            expira_em=estado.expira_em,
        )
