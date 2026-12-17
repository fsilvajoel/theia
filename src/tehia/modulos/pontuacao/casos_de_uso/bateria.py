"""Bateria do dia: o que perguntar no check-in e o que fazer com a resposta."""

from datetime import date, datetime
from enum import Enum, auto

from tehia.modulos.pontuacao.casos_de_uso.meta import SugerirMetaCasoDeUso, SugerirMetaIn
from tehia.modulos.pontuacao.dominio.bateria import (
    Bateria,
    ConsentimentoBateria,
    pode_coletar_bateria,
)
from tehia.modulos.pontuacao.providers.bateria import RepositorioBateria
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.shared.ids import UsuarioId


class PerguntaDoCheckin(Enum):
    NENHUMA = auto()
    CONSENTIMENTO = auto()
    BATERIA = auto()


class BateriaCasoDeUso:
    """Toda entrada recebe a flag e o encerramento: sem os dois, nada é perguntado nem gravado."""

    def __init__(self, repositorio: RepositorioBateria, dias: RepositorioDias) -> None:
        self._repositorio = repositorio
        self._sugerir = SugerirMetaCasoDeUso(dias)

    async def pergunta_do_checkin(
        self,
        usuario_id: UsuarioId,
        hoje: date,
        flag_ativa: bool,
        encerramento: str | None,
        agora: datetime,
    ) -> PerguntaDoCheckin:
        """O consentimento é pedido uma única vez; sem resposta, não se insiste."""
        if not pode_coletar_bateria(flag_ativa, encerramento, hoje, ConsentimentoBateria.ACEITO):
            return PerguntaDoCheckin.NENHUMA
        consentimento = await self._repositorio.consentimento(usuario_id)
        if consentimento is ConsentimentoBateria.ACEITO:
            return PerguntaDoCheckin.BATERIA
        if (
            consentimento is ConsentimentoBateria.AUSENTE
            and await self._repositorio.marcar_consentimento_pedido(usuario_id, agora)
        ):
            return PerguntaDoCheckin.CONSENTIMENTO
        return PerguntaDoCheckin.NENHUMA

    async def consentir(self, usuario_id: UsuarioId, aceito: bool, agora: datetime) -> None:
        if aceito:
            await self._repositorio.salvar_consentimento(
                usuario_id, ConsentimentoBateria.ACEITO, agora
            )
        else:
            await self.revogar(usuario_id, agora)

    async def revogar(self, usuario_id: UsuarioId, agora: datetime) -> None:
        """Recusa ou retirada: não pergunta mais e zera o que estiver gravado."""
        await self._repositorio.salvar_consentimento(
            usuario_id, ConsentimentoBateria.RETIRADO, agora
        )
        await self._repositorio.apagar_do_usuario(usuario_id)

    async def registrar(
        self,
        usuario_id: UsuarioId,
        hoje: date,
        bateria: Bateria,
        flag_ativa: bool,
        encerramento: str | None,
    ) -> int | None:
        """Devolve a meta do dia calibrada, ou ``None`` se nada pôde ser gravado."""
        consentimento = await self._repositorio.consentimento(usuario_id)
        if not pode_coletar_bateria(flag_ativa, encerramento, hoje, consentimento):
            return None
        meta = await self._sugerir.executar(SugerirMetaIn(usuario_id, hoje, bateria.fator))
        return await self._repositorio.registrar_bateria(usuario_id, hoje, bateria, meta)
