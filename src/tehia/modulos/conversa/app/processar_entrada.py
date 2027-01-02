"""Caso de uso ProcessarEntrada: uma transação por mensagem, efeitos só depois do commit."""

import asyncio
import time
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Final, Protocol

import structlog

from tehia.modulos.conversa.app.etapas import Decisao, Etapa
from tehia.modulos.conversa.app.executor import ExecutorEfeitos, ExecutorTransacional
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    Perguntar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import TIPO_MIDIA, MensagemRecebida, RespostaOpcao
from tehia.shared.portas.identidade import IdentidadePort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.transcricao import TranscricaoPort
from tehia.shared.resultado import Err, Ok, Resultado
from tehia.shared.timings import mark_decided, measure_stage

FLAGS: Final = ("eco_ativo", "roteamento_ia_ativo", "bateria_ativa")
_VERDADEIROS: Final = frozenset({"1", "true", "sim", "on"})
_log = structlog.get_logger()


class UnidadeTrabalhoPort(Protocol):
    """Transação única da fase 1; a sessão do banco fica atrás desta porta."""

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class FollowUp(Protocol):
    """Acrescenta ao fim da resposta, na mesma transação."""

    async def __call__(
        self, entrada: Entrada, actions: list[Acao], contexto: Contexto
    ) -> list[Acao]: ...


@dataclass(frozen=True, slots=True)
class Origem:
    """Canal e remetente de quem escreveu; só em memória, nunca em log."""

    canal: str
    remetente: str


@dataclass(frozen=True, slots=True)
class ProcessarEntrada:
    """Identifica, transcreve, roteia, grava (fase 1), commita e só então executa os efeitos.

    O áudio vive apenas em uma variável local: é transcrito e descartado,
    nunca entra no contexto, nas ações, nos eventos nem no estado.
    Falha na fase 1 desfaz a transação e relança; falha na fase 2 relança
    ``ErroEfeito`` para o chamador repetir (os efeitos já feitos são pulados).
    """

    identidade: IdentidadePort
    transcricao: TranscricaoPort
    repositorio_estado: RepositorioEstado
    roteador: Roteador
    etapa_crise: Etapa
    transacional: ExecutorTransacional
    efeitos: ExecutorEfeitos
    unidade_trabalho: UnidadeTrabalhoPort
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    follow_up: FollowUp | None = None

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        agora = self.relogio.agora()
        with measure_stage("identification"):
            usuario = await self._identificar(entrada, origem, agora)
        if isinstance(usuario, Err):
            return usuario
        flags = {chave: self._flag(chave) for chave in FLAGS}
        contexto = Contexto(
            usuario=usuario.valor,
            agora=agora,
            id_entrada=_id_entrada(entrada),
            flags=flags,
        )

        if isinstance(entrada, MensagemRecebida) and entrada.tipo == "audio":
            if not contexto.usuario.consented:
                audio = None  # sem aceite: nada vai à transcrição nem é guardado
                reply = ChaveTexto("onboarding.audio_sem_aceite")
                mark_decided()
                await self.efeitos.fase2([EnviarTexto(reply)], contexto)
                return Ok(None)
            with measure_stage("transcription"):
                transcrito = await self._transcrever(audio)
            audio = None  # descartado: nunca é guardado nem repassado
            if transcrito is None:
                mark_decided()
                await self.efeitos.fase2([EnviarTexto(ChaveTexto("geral.audio_falhou"))], contexto)
                return Ok(None)
            entrada = replace(entrada, tipo="texto", texto=transcrito)

        if isinstance(entrada, MensagemRecebida) and entrada.tipo == TIPO_MIDIA:
            mark_decided()
            await self.efeitos.fase2([EnviarTexto(ChaveTexto("geral.midia"))], contexto)
            return Ok(None)

        if flags["eco_ativo"]:
            return await self._eco(entrada, contexto)
        return await self._rotear(entrada, contexto)

    async def _identificar(
        self, entrada: Entrada, origem: Origem | None, agora: datetime
    ) -> Resultado[UsuarioContexto, list[Erro]]:
        if isinstance(entrada, EventoProativo):
            encontrado = await self.identidade.por_id(entrada.usuario_id)
            if encontrado is None:
                return Err([Erro("usuario.nao_encontrado", "Usuário do evento não existe.")])
            return Ok(encontrado)
        if isinstance(entrada, MensagemRecebida):
            canal, remetente = entrada.canal, entrada.remetente
        elif origem is not None:
            canal, remetente = origem.canal, origem.remetente
        else:
            return Err([Erro("entrada.sem_origem", "Resposta de opção sem canal e remetente.")])
        return Ok(await self.identidade.identificar(canal, remetente, agora))

    async def _transcrever(self, audio: bytes | None) -> str | None:
        """A porta é síncrona (HTTP bloqueante): roda numa thread para não travar o loop."""
        if audio is None:
            _log.warning("conversa.audio_ausente")
            return None
        resultado = await asyncio.to_thread(self.transcricao.transcrever, audio)
        if isinstance(resultado, Err):
            _log.warning("conversa.transcricao_falhou", codigo=resultado.erro.codigo)
            return None
        if not resultado.valor.strip():
            _log.warning("conversa.transcricao_vazia")
            return None
        return resultado.valor

    async def _eco(self, entrada: Entrada, contexto: Contexto) -> Resultado[None, list[Erro]]:
        """Só a etapa 0 (crise) roda; sem crise, devolve o texto ao usuário."""
        decisao = await self.etapa_crise.aplicar(entrada, None, contexto)
        if decisao is not None:
            await self._persistir_e_executar(_com_rota(decisao), contexto)
            return Ok(None)
        if not isinstance(entrada, MensagemRecebida) or not entrada.texto:
            return Ok(None)
        chave = f"{contexto.id_entrada}:eco"
        if not await self.efeitos.registro.marcar(chave, contexto.agora):
            return Ok(None)
        mark_decided()
        envio = await self.efeitos.canal.enviar_texto(contexto.usuario.destino, entrada.texto)
        if isinstance(envio, Err):
            await self.efeitos.registro.desmarcar(chave)
            return Err([Erro(envio.erro.codigo, envio.erro.mensagem)])
        return Ok(None)

    async def _rotear(self, entrada: Entrada, contexto: Contexto) -> Resultado[None, list[Erro]]:
        started = time.monotonic()
        try:
            with measure_stage("state"):
                estado = await self.repositorio_estado.obter(contexto.usuario.id, contexto.agora)
            with measure_stage("routing"):
                acoes = await self.roteador.handle(entrada, estado, contexto)
            acoes = _measured(acoes, round((time.monotonic() - started) * 1000))
            if self.follow_up is not None:
                acoes = await self.follow_up(entrada, acoes, contexto)
        except Exception:
            await self.unidade_trabalho.rollback()
            raise
        await self._persistir_e_executar(acoes, contexto)
        return Ok(None)

    async def _persistir_e_executar(self, acoes: list[Acao], contexto: Contexto) -> None:
        try:
            with measure_stage("persistence"):
                fase2 = await self.transacional.fase1(contexto.usuario.id, acoes, contexto)
                await self.unidade_trabalho.commit()
        except Exception:
            await self.unidade_trabalho.rollback()
            raise
        mark_decided()
        await self.efeitos.fase2(fase2, contexto)

    def _flag(self, chave: str) -> bool:
        valor = self.config.get(chave)
        return valor is not None and valor.strip().lower() in _VERDADEIROS


def _measured(acoes: list[Acao], ms: int) -> list[Acao]:
    """Junta à rota o resultado (só a chave do texto) e o tempo: nunca o que foi escrito."""
    reply = next((a.chave for a in acoes if isinstance(a, EnviarTexto | Perguntar)), "")
    return [
        replace(a, dados={**a.dados, "resultado": reply, "ms": ms})
        if isinstance(a, RegistrarEvento) and a.tipo == "rota.decidida"
        else a
        for a in acoes
    ]


def _com_rota(decisao: Decisao) -> list[Acao]:
    return [
        *decisao.acoes,
        RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": decisao.etapa}),
    ]


def _id_entrada(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida):
        return entrada.id_externo
    if isinstance(entrada, RespostaOpcao):
        return entrada.opcao_id
    return entrada.id_evento
