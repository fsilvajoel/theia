"""Etapa 1 do roteador: interpreta, por código, a resposta a uma pergunta com opções."""

import unicodedata
from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID

from tehia.modulos.conversa.app.etapas import Decisao, _iniciar, _tratar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
    EsquecerUsuario,
    LimparEstado,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import ESPERA_NUMERO, EstadoConversa
from tehia.shared.conversa.whatsapp_link import LINK_FLOW
from tehia.shared.ids import PerguntaId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.perguntas import PerguntaAberta, PerguntasPort

_MAX_OPCOES = 4
# Nestes fluxos a primeira opção só vale com o "1" digitado pela própria pessoa: nunca pelo
# rótulo, por mensagem encaminhada ou por voto de enquete.
_TYPED_ONLY = frozenset({LINK_FLOW})
_ERASE_FLOW = "apagar"
_NOT_ERASED = ChaveTexto("comandos.apagar.nao_concluido")


def _normalizar(texto: str) -> str:
    """Minúsculas, sem acento e com espaços colapsados."""
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    sem_acento = "".join(c for c in decomposto if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.split())


def _indice_da_opcao(texto: str, opcoes: tuple[str, ...]) -> int | None:
    """Número de 1 a 4 ou rótulo exato (sem acento nem caixa); None se não bate."""
    limpo = texto.strip()
    if limpo.isascii() and limpo.isdigit():
        numero = int(limpo)
        if 1 <= numero <= min(len(opcoes), _MAX_OPCOES):
            return numero - 1
        return None
    alvo = _normalizar(limpo)
    if not alvo:
        return None
    for indice, opcao in enumerate(opcoes):
        if _normalizar(opcao) == alvo:
            return indice
    return None


def _ignorada(motivo: str) -> Decisao:
    return Decisao(
        etapa="opcao",
        acoes=[RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": motivo})],
    )


@dataclass(frozen=True, slots=True)
class EtapaOpcao:
    """Registra a primeira resposta válida e entrega a opção ao fluxo dono da pergunta."""

    nome: ClassVar[str] = "opcao"

    registro: RegistroFluxos
    perguntas: PerguntasPort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if isinstance(entrada, RespostaOpcao):
            return await self._voto(entrada, estado, contexto)
        if isinstance(entrada, MensagemRecebida) and entrada.tipo == "texto":
            return await self._texto(entrada, estado, contexto)
        return None

    async def _voto(
        self, entrada: RespostaOpcao, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao:
        try:
            pergunta_id = PerguntaId(UUID(entrada.opcao_id.strip()))
        except ValueError:
            return _ignorada("desconhecida")
        pergunta = await self.perguntas.por_id(pergunta_id)
        if pergunta is None or pergunta.usuario_id != contexto.usuario.id:
            return _ignorada("desconhecida")
        if pergunta.respondida_em is not None:
            return _ignorada("ja_respondida")
        if pergunta.expira_em <= contexto.agora:
            return _ignorada("expirada")
        # A pergunta vai só como texto: qualquer voto é de outra enquete.
        if pergunta.fluxo in _TYPED_ONLY:
            return _ignorada("enquete")
        indice = _indice_da_opcao(entrada.texto, pergunta.opcoes)
        if indice is None:
            return _ignorada("opcao_invalida")
        return await self._responder(pergunta, indice, estado, contexto)

    async def _texto(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        pergunta = await self.perguntas.aberta_mais_recente(contexto.usuario.id, contexto.agora)
        if pergunta is None:
            return None
        # O dígito responde à pergunta mais recente; no empate, vale o fluxo que espera número.
        if (
            estado is not None
            and estado.dados.get(ESPERA_NUMERO) is True
            and entrada.texto.strip().isdigit()
            and pergunta.criada_em <= estado.atualizado_em
        ):
            return None
        indice = _indice_da_opcao(entrada.texto, pergunta.opcoes)
        if indice is None:
            return None
        if (
            indice == 0
            and pergunta.fluxo in _TYPED_ONLY
            and (entrada.encaminhada or entrada.texto.strip() != "1")
        ):
            return None
        return await self._responder(pergunta, indice, estado, contexto)

    async def _responder(
        self,
        pergunta: PerguntaAberta,
        indice: int,
        estado: EstadoConversa | None,
        contexto: Contexto,
    ) -> Decisao:
        registrada = await self.perguntas.marcar_respondida(
            pergunta.pergunta_id, indice, contexto.agora
        )
        if not registrada:
            # A pergunta do APAGAR sumiu (a conta foi juntada a outra no meio do caminho):
            # sem resposta, a pessoa acharia que apagou. Respondida por outra mensagem, ela
            # continua existindo e nada é enviado.
            if (
                pergunta.fluxo == _ERASE_FLOW
                and indice == 0
                and await self.perguntas.por_id(pergunta.pergunta_id) is None
            ):
                return Decisao(
                    etapa="opcao",
                    # ``EsquecerUsuario``: nada se grava em nome da conta que já não existe.
                    acoes=[
                        EsquecerUsuario(),
                        EnviarTexto(ChaveTexto("comandos.apagar.nao_concluido")),
                    ],
                )
            return _ignorada("ja_respondida")
        nome = pergunta.fluxo
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(
                etapa="opcao",
                acoes=[EnviarTexto(ChaveTexto("geral.em_breve")), LimparEstado()],
            )
        escolha = RespostaOpcao(opcao_id=str(indice + 1), texto=pergunta.opcoes[indice])
        if estado is not None and estado.fluxo == nome:
            return await _tratar(fluxo, escolha, estado, contexto, "opcao", nome)
        return await _iniciar(fluxo, escolha, contexto, "opcao", nome)
