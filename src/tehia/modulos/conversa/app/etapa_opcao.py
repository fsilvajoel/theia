"""Etapa 1 do roteador: interpreta, por código, a resposta a uma pergunta com opções."""

import unicodedata
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Final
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
from tehia.shared.conversa.estado import (
    AWAITS_CONFIRMATION,
    ESPERA_NUMERO,
    PASSIVE,
    EstadoConversa,
)
from tehia.shared.conversa.open_reminders import REMINDER_FLOW, has_rival_reminder
from tehia.shared.conversa.whatsapp_link import LINK_FLOW
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.perguntas import PerguntaAberta, PerguntasPort

_MAX_OPCOES = 4
# Nestes fluxos a primeira opção só vale com o "1" digitado pela própria pessoa: nunca pelo
# rótulo, por mensagem encaminhada ou por voto de enquete.
_TYPED_ONLY = frozenset({LINK_FLOW})
_ERASE_FLOW = "apagar"
_NOT_ERASED = ChaveTexto("comandos.apagar.nao_concluido")
_CAPTURE_FLOW: Final = "captura"
_DONE_FLOW: Final = "concluir"
_WHICH_ONE = ChaveTexto("conversa.duvida_salvar")
_ALREADY_RESOLVED: Final = ChaveTexto("lembrete.nada_pendente")
# Números que respondem a um lembrete (Fiz, Adiar, Hoje não).
_REMINDER_DIGITS: Final = frozenset({"1", "2", "3"})
# Jeitos de dizer "adiar" e "hoje não" ao lembrete, além do número e do rótulo.
_REMINDER_PHRASES: Final[Mapping[str, int]] = {
    "agora nao": 1,
    "depois": 1,
    "mais tarde": 1,
    "adiar": 1,
    "nao vou fazer hoje": 2,
    "hoje nao vai dar": 2,
}

# Id de cada pergunta de lembrete possível para a descrição da tarefa pendente.
RemindedTasks = Callable[[UsuarioId], Awaitable[Mapping[PerguntaId, str]]]
# Há lembrete já encerrado e ainda na validade da pergunta.
ClosedReminder = Callable[[UsuarioId, datetime], Awaitable[bool]]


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
    reminded: RemindedTasks | None = None
    closed_reminder: ClosedReminder | None = None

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
        if pergunta.fluxo == REMINDER_FLOW:
            abertas = await self.perguntas.abertas(contexto.usuario.id, contexto.agora)
            doubt = await self._doubt(pergunta, abertas, entrada.texto, estado, contexto)
            if doubt is not None:
                return doubt
        return await self._responder(pergunta, indice, estado, contexto)

    async def _texto(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        abertas = await self.perguntas.abertas(contexto.usuario.id, contexto.agora)
        if not abertas:
            return await self._late_answer(entrada, estado, contexto)
        pergunta = abertas[0]
        # O dígito responde à pergunta mais recente; no empate, vale o fluxo que espera número.
        if (
            estado is not None
            and estado.dados.get(ESPERA_NUMERO) is True
            and entrada.texto.strip().isdigit()
            and pergunta.criada_em <= estado.atualizado_em
        ):
            return None
        indice = _indice_da_opcao(entrada.texto, pergunta.opcoes)
        if indice is None and pergunta.fluxo == REMINDER_FLOW and not entrada.encaminhada:
            indice = _REMINDER_PHRASES.get(_normalizar(entrada.texto).strip(" .,!?"))
        if indice is None:
            return None
        if (
            indice == 0
            and pergunta.fluxo in _TYPED_ONLY
            and (entrada.encaminhada or entrada.texto.strip() != "1")
        ):
            return None
        if pergunta.fluxo == REMINDER_FLOW:
            doubt = await self._doubt(pergunta, abertas, entrada.texto, estado, contexto)
            if doubt is not None:
                return doubt
        return await self._responder(pergunta, indice, estado, contexto)

    async def _late_answer(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        """ "1" a um lembrete resolvido em outro lugar (portal, Muse) não vira tarefa."""
        if (
            self.closed_reminder is None
            or entrada.encaminhada
            or entrada.texto.strip() not in _REMINDER_DIGITS
            or (estado is not None and estado.dados.get(PASSIVE) is not True)
            or not await self.closed_reminder(contexto.usuario.id, contexto.agora)
        ):
            return None
        return Decisao(etapa="opcao", acoes=[EnviarTexto(_ALREADY_RESOLVED)])

    async def _doubt(
        self,
        newest: PerguntaAberta,
        abertas: Sequence[PerguntaAberta],
        texto: str,
        estado: EstadoConversa | None,
        contexto: Contexto,
    ) -> Decisao | None:
        """Resposta que serve a este lembrete e a outra coisa: pergunta em vez de agir.

        ``None``: não há dúvida.
        """
        if self.reminded is None:
            return None
        digit = texto.strip().rstrip(".").isdigit()
        # O número pode ser da lista (a confirmar ou já mostrada) que veio antes do lembrete.
        confirming = (
            digit
            and estado is not None
            and estado.fluxo == _CAPTURE_FLOW
            and estado.dados.get(AWAITS_CONFIRMATION) is True
        )
        listing = (
            digit
            and estado is not None
            and estado.fluxo in (_DONE_FLOW, "remover")
            and estado.dados.get(ESPERA_NUMERO) is True
        )
        others = [q for q in abertas if q.pergunta_id != newest.pergunta_id]
        if not (confirming or listing or any(q.fluxo == REMINDER_FLOW for q in others)):
            return None
        targets = await self.reminded(contexto.usuario.id)
        task = targets.get(newest.pergunta_id)
        if task is None:
            return None
        if confirming:
            return Decisao(
                etapa="opcao",
                acoes=[
                    EnviarTexto(_WHICH_ONE, {"tarefa": task}),
                    RegistrarEvento(TipoEvento("opcao.duvida"), {"motivo": "confirmacao"}),
                ],
            )
        if not (listing or has_rival_reminder(newest, others, targets)):
            return None
        done_flow = self.registro.obter(_DONE_FLOW)
        if done_flow is None:
            return None
        ask = MensagemRecebida("evolution", contexto.id_entrada, "", "texto", "concluir", False, "")
        return await _iniciar(done_flow, ask, contexto, "opcao", _DONE_FLOW)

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
                        EnviarTexto(_NOT_ERASED),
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
